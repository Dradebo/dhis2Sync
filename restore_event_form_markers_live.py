#!/usr/bin/env python3
import base64
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/Users/sean/Documents/GitHub/dhis2Sync")
OUT = ROOT / "docs/seed-extracted/POCUS workbook_xlsx_xml"
PAYLOAD_PATH = OUT / "custom_forms_metadata_payload.json"
PREVIEW_DIR = OUT / "form_previews"
ENV = ROOT / ".env.qa"

TARGETS = {
    "uqS5woWHHXe": ("payload", None),
    "i0YZ6nO0lVd": ("preview", PREVIEW_DIR / "programStage_tT75nSXNpoz_POCUS___Individual_Patient_Data_Collection_Form.html"),
    "uRIxNh34kd5": ("payload", None),
    "v2bOOZ2WfiL": ("payload", None),
    "iAx3uBlZHss": ("payload", None),
    "SqSumwABrtB": ("payload", None),
}


def load_env(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k] = v.strip().strip('"').strip("'")
    return env


ENVV = load_env(ENV)
BASE = ENVV["QA_DHIS2_URL"].rstrip("/")
if BASE.endswith("/api"):
    BASE = BASE[:-4]
AUTH = base64.b64encode(f"{ENVV['QA_DHIS2_USERNAME']}:{ENVV['QA_DHIS2_PASSWORD']}".encode()).decode()


def api_get(path: str, fields: str | None = None) -> dict:
    url = f"{BASE}/api/{path.lstrip('/')}"
    if fields:
        url += "?" + urllib.parse.urlencode({"fields": fields})
    req = urllib.request.Request(url)
    req.add_header("Authorization", f"Basic {AUTH}")
    req.add_header("Accept", "application/json")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def api_post_metadata(payload: dict) -> dict:
    url = f"{BASE}/api/metadata?importStrategy=UPDATE&mergeMode=REPLACE"
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Authorization", f"Basic {AUTH}")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def extract_preview_html(path: Path) -> str:
    text = path.read_text()
    match = re.search(r"(<div class='pocus-custom-form'.*?</div>)\s*</body>", text, re.S)
    if not match:
        raise RuntimeError(f"Could not extract preview HTML from {path}")
    return match.group(1)


def payload_html_map() -> dict[str, str]:
    obj = json.loads(PAYLOAD_PATH.read_text())
    return {item["id"]: item.get("htmlCode") or "" for item in obj.get("dataEntryForms", [])}


def source_html(form_id: str, payload_map: dict[str, str]) -> str:
    source_type, source_path = TARGETS[form_id]
    if source_type == "payload":
        html = payload_map.get(form_id) or ""
        if not html:
            raise RuntimeError(f"Missing payload HTML for {form_id}")
        return html
    return extract_preview_html(source_path)


def backup_live() -> Path:
    fields = (
        "id,name,htmlCode,lastUpdated,lastUpdatedBy[id,name],"
        "publicAccess,externalAccess,"
        "userGroupAccesses[id,access,userGroup[id,name]],"
        "userAccesses[id,access,user[id,name]]"
    )
    payload = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "forms": [api_get(f"dataEntryForms/{form_id}.json", fields) for form_id in TARGETS],
    }
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    path = OUT / f"event_form_marker_restore_backup_{stamp}.json"
    path.write_text(json.dumps(payload, indent=2))
    return path


def main() -> None:
    payload_map = payload_html_map()
    backup_path = backup_live()

    forms = []
    for form_id in TARGETS:
        current = api_get(
            f"dataEntryForms/{form_id}.json",
            "id,name,publicAccess,externalAccess,userGroupAccesses[id,access,userGroup[id,name]],userAccesses[id,access,user[id,name]]",
        )
        forms.append(
            {
                "id": form_id,
                "name": current.get("name") or "",
                "htmlCode": source_html(form_id, payload_map),
                "publicAccess": current.get("publicAccess"),
                "externalAccess": current.get("externalAccess"),
                "userGroupAccesses": current.get("userGroupAccesses") or [],
                "userAccesses": current.get("userAccesses") or [],
            }
        )

    result = api_post_metadata({"dataEntryForms": forms})

    verify = {}
    for form_id in TARGETS:
        live = api_get(f"dataEntryForms/{form_id}.json", "id,name,htmlCode,lastUpdated")
        html = live.get("htmlCode") or ""
        verify[form_id] = {
            "name": live.get("name"),
            "markers": len(re.findall(r"\[[A-Za-z][A-Za-z0-9]{10}\]", html)),
            "entryfields": html.count('name="entryfield"') + html.count("name='entryfield'"),
            "radios": html.count('type="radio"') + html.count("type='radio'"),
            "lastUpdated": live.get("lastUpdated"),
        }

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    result_path = OUT / f"event_form_marker_restore_result_{stamp}.json"
    result_path.write_text(
        json.dumps(
            {
                "backup": str(backup_path),
                "result": result,
                "verify": verify,
                "sourcePayload": str(PAYLOAD_PATH),
            },
            indent=2,
        )
    )
    print(result_path)


if __name__ == "__main__":
    main()
