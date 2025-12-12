import os
import logging
import requests
import json
import time
from datetime import datetime
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from tqdm import tqdm

# --- CONFIGURATION ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("cleanup.log", mode="a")
    ],  # Append mode to keep history
)

load_dotenv()

# Inputs
_url = os.getenv("DHIS2_URL", "").strip()
if _url.endswith("/"):
    _url = _url[:-1]
DHIS2_URL = _url

USERNAME = os.getenv("DHIS2_USERNAME", "").strip()
PASSWORD = os.getenv("DHIS2_PASSWORD", "").strip()
DATASET_ID = os.getenv("DATASET_ID", "").strip()
PERIODS_RAW = os.getenv("PERIODS", "")
ORG_UNITS_RAW = os.getenv("ORG_UNITS", "")
INCLUDE_CHILDREN = os.getenv("INCLUDE_CHILDREN", "true").lower() == "true"
USE_PAGINATION = os.getenv("USE_PAGINATION", "false").lower() == "true"
PAGE_SIZE = int(os.getenv("PAGE_SIZE", "2000"))

# State File
STATE_FILE = "resume.json"
PAGES_PER_BATCH = 10

# Session Setup
retry_strategy = Retry(
    total=5,
    backoff_factor=2,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["HEAD", "GET", "OPTIONS", "POST"],
)
adapter = HTTPAdapter(max_retries=retry_strategy)
session = requests.Session()
session.mount("https://", adapter)
session.mount("http://", adapter)
session.auth = (USERNAME, PASSWORD)
session.headers.update(
    {"Content-Type": "application/json", "Accept": "application/json"}
)


# --- RESUME LOGIC ---
def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                return json.load(f)
        except:
            return {}
    return {}


def save_state(period, root_ou, page):
    state = load_state()
    if period not in state:
        state[period] = {}

    state[period][root_ou] = page

    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def clear_state(period, root_ou):
    state = load_state()
    if period in state and root_ou in state[period]:
        del state[period][root_ou]
        with open(STATE_FILE, "w") as f:
            json.dump(state, f, indent=2)


# --- CORE LOGIC ---
def check_connection():
    tqdm.write("[-] Testing connection...")
    try:
        r = session.get(f"{DHIS2_URL}/system/info", timeout=30)
        try:
            v = r.json().get("version", "Unknown")
            tqdm.write(f"[+] Connected to DHIS2 {v}")
            return True
        except json.JSONDecodeError:
            tqdm.write(f"[!] Connection Failed. Server returned HTML.")
            return False
    except Exception as e:
        tqdm.write(f"[!] Network Error: {e}")
        return False


def fetch_page_robust(params, page):
    p = params.copy()
    p["page"] = page
    p["pageSize"] = PAGE_SIZE

    for attempt in range(1, 4):
        try:
            response = session.get(f"{DHIS2_URL}/dataValueSets", params=p, timeout=120)
            if response.status_code in [404, 409]:
                return []
            response.raise_for_status()
            return response.json().get("dataValues", [])
        except json.JSONDecodeError:
            logging.warning(f"Page {page}: Invalid JSON (Attempt {attempt}).")
            time.sleep(2)
        except Exception as e:
            logging.warning(f"Page {page}: Error {e} (Attempt {attempt}).")
            time.sleep(2)
    return None


def mark_batch_complete(org_unit_ids, period):
    if not org_unit_ids:
        return
    ou_list = list(org_unit_ids)
    BATCH = 100
    now = datetime.now().strftime("%Y-%m-%d")

    for i in range(0, len(ou_list), BATCH):
        chunk = ou_list[i : i + BATCH]
        payload = [
            {
                "dataSet": DATASET_ID,
                "period": period,
                "organisationUnit": ou,
                "completed": True,
                "date": now,
                "storedBy": "script",
            }
            for ou in chunk
        ]

        try:
            session.post(
                f"{DHIS2_URL}/completeDataSetRegistrations",
                json={"completeDataSetRegistrations": payload},
                timeout=60,
            )
        except Exception as e:
            logging.error(f"Upload failed for batch {i}: {e}")


def process_period_for_ou(root_ou, period):
    base_params = {
        "dataSet": DATASET_ID,
        "period": period,
        "orgUnit": root_ou,
        "children": "true" if INCLUDE_CHILDREN else "false",
    }

    # 1. Check Resume State
    state = load_state()
    start_page = 1
    if period in state and root_ou in state[period]:
        start_page = state[period][root_ou] + 1  # Start on the NEXT page
        tqdm.write(
            f"  > [RESUME] Found saved state. Resuming {period} from Page {start_page}..."
        )

    checkpoint_buffer = set()
    total_units_found = 0
    page = start_page

    with tqdm(
        desc=f"Scanning {period}", unit="pg", initial=start_page, leave=False
    ) as pbar:
        while True:
            data = fetch_page_robust(base_params, page)

            if data is None:  # Error
                pbar.write(f"[!] Skipped page {page} due to errors.")
                page += 1
                continue

            if not data and page > 1:  # End of Data
                break

            for item in data:
                checkpoint_buffer.add(item["orgUnit"])

            # CHECKPOINT
            if page % PAGES_PER_BATCH == 0:
                if checkpoint_buffer:
                    pbar.set_postfix({"Action": "Saving..."})
                    mark_batch_complete(checkpoint_buffer, period)
                    total_units_found += len(checkpoint_buffer)
                    checkpoint_buffer.clear()

                # KEY: Update resume file
                save_state(period, root_ou, page)
                pbar.set_postfix({"Found": total_units_found})

            if len(data) < PAGE_SIZE:
                # Last page logic
                if checkpoint_buffer:
                    mark_batch_complete(checkpoint_buffer, period)
                # We finished! Clear state for this OU so next run starts fresh if needed
                clear_state(period, root_ou)
                break

            page += 1
            pbar.update(1)


def main():
    os.system("cls" if os.name == "nt" else "clear")
    print("--- DHIS2 METADATA CLEANUP: RESILIENT EDITION ---")

    if not check_connection():
        return

    target_org_units = [ou.strip() for ou in ORG_UNITS_RAW.split(",") if ou.strip()]
    target_periods = [p.strip() for p in PERIODS_RAW.split(",") if p.strip()]

    for period in tqdm(target_periods, desc="Overall Progress", unit="period"):
        logging.info(f"--- STARTING {period} ---")

        for root_ou in target_org_units:
            # We iterate OUs explicitly now to allow granular resuming per OU
            process_period_for_ou(root_ou, period)

    print("\n[+] Done. Check 'cleanup.log'.")


if __name__ == "__main__":
    main()
