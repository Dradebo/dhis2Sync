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
ENV = ROOT / ".env.qa"

FORM_IDS = {
    "iAx3uBlZHss": "POC - Quantitative Midwife Survey",
    "SqSumwABrtB": "POC - Quantitative Patient Survey",
    "i0YZ6nO0lVd": "POC - Individual Patient Data Collection Form",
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
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST")
    req.add_header("Authorization", f"Basic {AUTH}")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def backup_live() -> Path:
    fields = (
        "id,name,htmlCode,lastUpdated,lastUpdatedBy[id,name],"
        "publicAccess,externalAccess,"
        "userGroupAccesses[id,access,userGroup[id,name]],"
        "userAccesses[id,access,user[id,name]]"
    )
    payload = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "forms": [api_get(f"dataEntryForms/{form_id}.json", fields) for form_id in FORM_IDS],
    }
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    path = OUT / f"event_form_label_guidance_backup_{stamp}.json"
    path.write_text(json.dumps(payload, indent=2))
    return path


def strip_visible_scheme_prefixes(html: str) -> str:
    html = re.sub(r"(?<=>)\s*(Midwife|Patient):\s+", "", html)
    html = html.replace("Midwife: ", "")
    html = html.replace("Patient: ", "")
    return html


def refine_ipdcf_guidance(html: str) -> str:
    old_title = "If yes, complete items 9a to 9d below."
    new_title = "Complete items 9a to 9d only when an ultrasound is documented in the chart."
    if old_title in html:
        html = html.replace(old_title, new_title)

    old_instr = (
        "Answer Yes or No, then complete items 9a to 9d only when the answer is Yes and ultrasound information is documented in the chart."
    )
    new_instr = (
        "Complete items 9a to 9d only when the chart documents a pregnancy-related ultrasound during this pregnancy. "
        "If no ultrasound is documented, leave items 9a to 9d blank."
    )
    if old_instr in html:
        html = html.replace(old_instr, new_instr)
    elif new_instr not in html:
        html = html.replace(new_title, f"{new_title}</span></div><div class=\"pocus-instr\">{new_instr}")

    html = html.replace(
        "If yes: how many ultrasounds did the patient obtain during this pregnancy?",
        "How many ultrasounds did the patient obtain during this pregnancy?",
    )
    html = html.replace(
        "If yes: what was the gestational age of the first ultrasound during this pregnancy?",
        "What was the gestational age of the first ultrasound during this pregnancy?",
    )
    html = html.replace(
        "If yes: Were any of the following complications found on the ultrasound(s)?",
        "Were any of the following complications found on the ultrasound(s)?",
    )
    return html


def build_update(form_id: str, current: dict) -> dict:
    html = current.get("htmlCode") or ""
    if form_id in {"iAx3uBlZHss", "SqSumwABrtB"}:
        html = strip_visible_scheme_prefixes(html)
    if form_id == "i0YZ6nO0lVd":
        html = refine_ipdcf_guidance(html)
    return {
        "id": form_id,
        "name": current.get("name") or "",
        "htmlCode": html,
        "publicAccess": current.get("publicAccess"),
        "externalAccess": current.get("externalAccess"),
        "userGroupAccesses": current.get("userGroupAccesses") or [],
        "userAccesses": current.get("userAccesses") or [],
    }


def verify_form(form_id: str) -> dict:
    live = api_get(f"dataEntryForms/{form_id}.json", "id,name,htmlCode,lastUpdated")
    html = live.get("htmlCode") or ""
    stage_fields = len(re.findall(r'id=["\'][A-Za-z][A-Za-z0-9]{10}-[A-Za-z][A-Za-z0-9]{10}-val["\']', html))
    return {
        "name": live.get("name") or "",
        "lastUpdated": live.get("lastUpdated") or "",
        "stageAttachedFields": stage_fields,
        "midwifePrefixesVisible": len(re.findall(r">\\s*Midwife:\\s+", html)),
        "patientPrefixesVisible": len(re.findall(r">\\s*Patient:\\s+", html)),
        "hasExplicitUltrasoundInstruction": "If no ultrasound is documented, leave items 9a to 9d blank." in html,
        "hasIfYesPrompt": "If yes:" in html,
    }


def main() -> None:
    backup_path = backup_live()
    forms = []
    for form_id in FORM_IDS:
        current = api_get(
            f"dataEntryForms/{form_id}.json",
            "id,name,htmlCode,publicAccess,externalAccess,userGroupAccesses[id,access,userGroup[id,name]],userAccesses[id,access,user[id,name]]",
        )
        forms.append(build_update(form_id, current))

    result = api_post_metadata({"dataEntryForms": forms})
    verify = {form_id: verify_form(form_id) for form_id in FORM_IDS}

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    result_path = OUT / f"event_form_label_guidance_result_{stamp}.json"
    result_path.write_text(
        json.dumps(
            {
                "timestampUtc": stamp,
                "instance": BASE,
                "backup": str(backup_path),
                "result": result,
                "verification": verify,
                "protectedSurfacesTouched": [
                    "question labels",
                    "instruction text",
                ],
                "userApprovalInThread": True,
            },
            indent=2,
        )
    )
    print(result_path)


if __name__ == "__main__":
    main()
