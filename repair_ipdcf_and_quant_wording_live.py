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

IPDCF_STAGE_ID = "tT75nSXNpoz"
IPDCF_FORM_ID = "i0YZ6nO0lVd"
QMWS_FORM_ID = "iAx3uBlZHss"
QPS_FORM_ID = "SqSumwABrtB"

IPDCF_RESTORE_ORDER = [
    ("N1S9F9bfIST", 45),
    ("qbduZoODxGZ", 46),
    ("ZJnwwVtlPCz", 47),
    ("UxKnKEaTE2G", 48),
    ("t2HGLwwv1t4", 49),
    ("cxjKNvQ1hd9", 50),
    ("GthOFPrBAV0", 51),
    ("Py5iuZBDG1x", 52),
    ("P5Sk8gU2EQ2", 53),
    ("ZQGIgGjInHl", 54),
    ("xNvPJ34bxB0", 55),
    ("YXO6rU5Pdal", 56),
    ("MPGxINKBc4t", 57),
    ("hSSHkD4IwBJ", 58),
    ("sAk1WaAYwJo", 59),
    ("zHnSCNyjylc", 60),
    ("SRXG1bxZzsA", 61),
    ("chQmdIdv8DD", 62),
    ("y2ChfxvkPyS", 63),
]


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
    payload = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "programStage": api_get(
            f"programStages/{IPDCF_STAGE_ID}.json",
            "id,name,repeatable,program[id,name],dataEntryForm[id,name],programStageDataElements[sortOrder,compulsory,dataElement[id,name,formName,optionSet[id,name],valueType]]",
        ),
        "forms": [
            api_get(
                f"dataEntryForms/{form_id}.json",
                "id,name,htmlCode,lastUpdated,lastUpdatedBy[id,name],publicAccess,externalAccess,"
                "userGroupAccesses[id,access,userGroup[id,name]],userAccesses[id,access,user[id,name]]",
            )
            for form_id in [IPDCF_FORM_ID, QMWS_FORM_ID, QPS_FORM_ID]
        ],
    }
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    path = OUT / f"ipdcf_quant_repair_backup_{stamp}.json"
    path.write_text(json.dumps(payload, indent=2))
    return path


def load_ipdcf_working_html() -> str:
    return (OUT / "ipdcf_form_live_2026-03-12.html").read_text()


def clean_quant_headers(html: str) -> str:
    replacements = {
        "Confidence (Matrix)": "Confidence",
        "Findings Frequency (Matrix)": "Findings Identified",
        "Barriers (Multi-select)": "Barriers",
        "Previous Pregnancies (Multi-select)": "Previous Pregnancy Conditions",
    }
    for old, new in replacements.items():
        html = html.replace(f"<h3>{old}</h3>", f"<h3>{new}</h3>")
    return html


def build_stage_payload(current: dict) -> dict:
    existing = {
        (row.get("dataElement") or {}).get("id"): row
        for row in (current.get("programStageDataElements") or [])
        if (row.get("dataElement") or {}).get("id")
    }
    sort_override = {de_id: sort_order for de_id, sort_order in IPDCF_RESTORE_ORDER}
    ordered: list[tuple[int, str, dict]] = []
    for de_id, row in existing.items():
        row_sort = row.get("sortOrder") if isinstance(row.get("sortOrder"), int) else 10**6
        ordered.append((sort_override.get(de_id, row_sort), de_id, row))
    for de_id, sort_order in IPDCF_RESTORE_ORDER:
        if de_id not in existing:
            ordered.append((sort_order, de_id, {"compulsory": False, "dataElement": {"id": de_id}}))

    ordered.sort(key=lambda item: (item[0], item[1]))
    pdes = []
    for sort_order, de_id, row in ordered:
        row = existing.get(de_id)
        if row is None:
            row = {"compulsory": False, "dataElement": {"id": de_id}}
        compulsory = bool((row or {}).get("compulsory"))
        pdes.append(
            {
                "sortOrder": sort_order,
                "compulsory": compulsory,
                "dataElement": {"id": de_id},
            }
        )
    return {
        "id": current["id"],
        "name": current.get("name") or "",
        "repeatable": bool(current.get("repeatable")),
        "program": {"id": ((current.get("program") or {}).get("id"))},
        "dataEntryForm": {"id": ((current.get("dataEntryForm") or {}).get("id"))},
        "programStageDataElements": pdes,
    }


def build_form_payload(form_id: str, html: str) -> dict:
    current = api_get(
        f"dataEntryForms/{form_id}.json",
        "id,name,publicAccess,externalAccess,userGroupAccesses[id,access,userGroup[id,name]],userAccesses[id,access,user[id,name]]",
    )
    return {
        "id": form_id,
        "name": current.get("name") or "",
        "htmlCode": html,
        "publicAccess": current.get("publicAccess"),
        "externalAccess": current.get("externalAccess"),
        "userGroupAccesses": current.get("userGroupAccesses") or [],
        "userAccesses": current.get("userAccesses") or [],
    }


def verify() -> dict:
    stage = api_get(
        f"programStages/{IPDCF_STAGE_ID}.json",
        "id,name,programStageDataElements[sortOrder,dataElement[id,name]]",
    )
    linked = [(row.get("sortOrder"), (row.get("dataElement") or {}).get("id")) for row in (stage.get("programStageDataElements") or [])]
    forms = {}
    for form_id in [IPDCF_FORM_ID, QMWS_FORM_ID, QPS_FORM_ID]:
        live = api_get(f"dataEntryForms/{form_id}.json", "id,name,htmlCode,lastUpdated")
        html = live.get("htmlCode") or ""
        forms[form_id] = {
            "name": live.get("name") or "",
            "lastUpdated": live.get("lastUpdated") or "",
            "stageAttachedFields": len(re.findall(r'id=[\"\\\'][A-Za-z][A-Za-z0-9]{10}-[A-Za-z][A-Za-z0-9]{10}-val[\"\\\']', html)),
            "headings": re.findall(r"<h3[^>]*>(.*?)</h3>", html),
            "hasQuestion9YesNo": f'{IPDCF_STAGE_ID}-N1S9F9bfIST-val' in html,
            "has9cLocationField": f'{IPDCF_STAGE_ID}-UxKnKEaTE2G-val' in html,
            "has9cManagementField": f'{IPDCF_STAGE_ID}-t2HGLwwv1t4-val' in html,
        }
    return {
        "stageDataElements": linked,
        "forms": forms,
    }


def main() -> None:
    backup_path = backup_live()

    current_stage = api_get(
        f"programStages/{IPDCF_STAGE_ID}.json",
        "id,name,repeatable,program[id,name],dataEntryForm[id,name],programStageDataElements[sortOrder,compulsory,dataElement[id,name]]",
    )

    ipdcf_html = load_ipdcf_working_html()
    qmws_html = clean_quant_headers(api_get(f"dataEntryForms/{QMWS_FORM_ID}.json", "htmlCode").get("htmlCode") or "")
    qps_html = clean_quant_headers(api_get(f"dataEntryForms/{QPS_FORM_ID}.json", "htmlCode").get("htmlCode") or "")

    payload = {
        "programStages": [build_stage_payload(current_stage)],
        "dataEntryForms": [
            build_form_payload(IPDCF_FORM_ID, ipdcf_html),
            build_form_payload(QMWS_FORM_ID, qmws_html),
            build_form_payload(QPS_FORM_ID, qps_html),
        ],
    }
    result = api_post_metadata(payload)
    verification = verify()

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    result_path = OUT / f"ipdcf_quant_repair_result_{stamp}.json"
    result_path.write_text(
        json.dumps(
            {
                "timestampUtc": stamp,
                "instance": BASE,
                "backup": str(backup_path),
                "result": result,
                "verification": verification,
                "protectedSurfacesTouched": [
                    "section headings",
                    "question labels",
                    "form layout structure",
                    "program stage data element attachments",
                ],
                "userApprovalInThread": True,
            },
            indent=2,
        )
    )
    print(result_path)


if __name__ == "__main__":
    main()
