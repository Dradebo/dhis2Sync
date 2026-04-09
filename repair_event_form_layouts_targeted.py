#!/usr/bin/env python3
import base64
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from pocus_repair_forms_and_ou import (
    CURATED_LAYOUTS_PATH,
    PREVIEW_DIR,
    SOURCE_LAYOUT_PAYLOAD,
    Dhis2Api,
    UID_RE,
    build_numeric_layout,
    build_paper_layout,
    build_stage_form_html,
    extract_style_block,
    load_source_layouts,
    normalize,
)

ROOT = Path("/Users/sean/Documents/GitHub/dhis2Sync")
OUT = ROOT / "docs/seed-extracted/POCUS workbook_xlsx_xml"
ENV = ROOT / ".env.qa"
IPDCF_SOURCE = OUT / "ipdcf_form_live_2026-03-12.html"
IPDCF_REMOVE = {
    "N1S9F9bfIST",
    "UxKnKEaTE2G",
    "t2HGLwwv1t4",
    "cxjKNvQ1hd9",
    "GthOFPrBAV0",
    "Py5iuZBDG1x",
    "P5Sk8gU2EQ2",
    "ZQGIgGjInHl",
    "xNvPJ34bxB0",
    "YXO6rU5Pdal",
    "MPGxINKBc4t",
    "hSSHkD4IwBJ",
    "sAk1WaAYwJo",
    "zHnSCNyjylc",
    "SRXG1bxZzsA",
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


def backup_live(form_ids: list[str]) -> Path:
    fields = (
        "id,name,htmlCode,lastUpdated,lastUpdatedBy[id,name],"
        "publicAccess,externalAccess,"
        "userGroupAccesses[id,access,userGroup[id,name]],"
        "userAccesses[id,access,user[id,name]]"
    )
    payload = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "forms": [api_get(f"dataEntryForms/{form_id}.json", fields) for form_id in form_ids],
    }
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    path = OUT / f"event_form_layout_repair_backup_{stamp}.json"
    path.write_text(json.dumps(payload, indent=2))
    return path


def strip_ipdcf_extras(html: str) -> str:
    rows = re.findall(r"<tr.*?</tr>", html, re.S)
    kept = []
    for row in rows:
        if any(uid in row for uid in IPDCF_REMOVE):
            continue
        kept.append(row)
    rebuilt = re.sub(r"<tr.*?</tr>", "", html, flags=re.S)
    marker = "<table class=\"pocus-table\"><tbody>"
    if marker in rebuilt:
        rebuilt = rebuilt.replace(marker, marker + "\n" + "\n".join(kept), 1)
    return rebuilt


def build_stage_html(api: Dhis2Api, stage_id: str, source_layouts: dict, question_map: dict, tracker_program_id: str, css: str) -> str:
    resp = api.get(
        f"programStages/{stage_id}.json?fields=id,name,repeatable,dataEntryForm[id,name],program[id,name],"
        "programStageDataElements[sortOrder,compulsory,dataElement[id,name,code,valueType,formName,optionSet[id,name]]],"
        "programStageSections[id,name,sortOrder,dataElements[id]]"
    )
    stage = resp.payload
    stage["_programId"] = normalize((stage.get("program") or {}).get("id"))
    form_id = normalize(((stage.get("dataEntryForm") or {}).get("id")))
    source_layout = source_layouts.get(form_id)
    stage_de_items = []
    for row in sorted(stage.get("programStageDataElements") or [], key=lambda x: x.get("sortOrder") if isinstance(x.get("sortOrder"), int) else 10**6):
        de = row.get("dataElement") or {}
        de_id = normalize(de.get("id"))
        if UID_RE.match(de_id):
            stage_de_items.append({"id": de_id, "name": normalize(de.get("name"))})

    stage_lower = normalize(stage.get("name")).lower()
    if "individual patient data collection form" in stage_lower and stage_de_items:
        base_order = [normalize(x.get("id")) for x in stage_de_items if UID_RE.match(normalize(x.get("id")))]
        paper_layout = build_paper_layout(
            stage.get("name"),
            stage_de_items,
            base_order,
            fallback_labels=dict((source_layout or {}).get("labelById") or {}),
            min_match_ratio=0.30,
            min_score=0.22,
        )
        source_layout = paper_layout if paper_layout else build_numeric_layout(stage_de_items, section_name="Chart Abstraction")
    else:
        stage_ids = [normalize(x.get("id")) for x in stage_de_items if UID_RE.match(normalize(x.get("id")))]
        base_order = [de_id for de_id in (source_layout or {}).get("order", []) if de_id in stage_ids]
        base_order.extend([de_id for de_id in stage_ids if de_id not in base_order])
        paper_layout = build_paper_layout(
            stage.get("name"),
            stage_de_items,
            base_order,
            fallback_labels=dict((source_layout or {}).get("labelById") or {}),
            min_match_ratio=0.35,
            min_score=0.26,
        )
        if paper_layout:
            source_layout = paper_layout
        elif not source_layout:
            source_layout = build_numeric_layout(stage_de_items, section_name="Data Entry")

    html_code, _, _, _ = build_stage_form_html(stage, css, question_map, source_layout, tracker_program_id)
    return html_code


def main() -> None:
    config = json.loads((ROOT / "config.json").read_text())
    api = Dhis2Api(BASE, ENVV["QA_DHIS2_USERNAME"], ENVV["QA_DHIS2_PASSWORD"])
    source_layouts, question_map = load_source_layouts(SOURCE_LAYOUT_PAYLOAD, PREVIEW_DIR, CURATED_LAYOUTS_PATH)
    tracker_program_id = normalize((config.get("program_uids") or {}).get("tracker"))
    css = extract_style_block(api_get("dataEntryForms/uqS5woWHHXe.json", "htmlCode").get("htmlCode", ""))

    backup_path = backup_live(["uqS5woWHHXe", "i0YZ6nO0lVd", "iAx3uBlZHss", "SqSumwABrtB"])

    course_html = build_stage_html(api, "IbTUtwOtAv9", source_layouts, question_map, tracker_program_id, css)
    qmws_html = build_stage_html(api, "x1b6OtRwhHp", source_layouts, question_map, tracker_program_id, css)
    qps_html = build_stage_html(api, "u8uTN2UL2cC", source_layouts, question_map, tracker_program_id, css)
    ipdcf_html = strip_ipdcf_extras(IPDCF_SOURCE.read_text(errors="ignore"))

    forms = []
    for form_id, html_code in {
        "uqS5woWHHXe": course_html,
        "i0YZ6nO0lVd": ipdcf_html,
        "iAx3uBlZHss": qmws_html,
        "SqSumwABrtB": qps_html,
    }.items():
        current = api_get(
            f"dataEntryForms/{form_id}.json",
            "id,name,publicAccess,externalAccess,userGroupAccesses[id,access,userGroup[id,name]],userAccesses[id,access,user[id,name]]",
        )
        forms.append(
            {
                "id": form_id,
                "name": current.get("name") or "",
                "htmlCode": html_code,
                "publicAccess": current.get("publicAccess"),
                "externalAccess": current.get("externalAccess"),
                "userGroupAccesses": current.get("userGroupAccesses") or [],
                "userAccesses": current.get("userAccesses") or [],
            }
        )

    result = api_post_metadata({"dataEntryForms": forms})
    verify = {}
    for form_id in ["uqS5woWHHXe", "i0YZ6nO0lVd", "iAx3uBlZHss", "SqSumwABrtB"]:
        live = api_get(f"dataEntryForms/{form_id}.json", "id,name,htmlCode,lastUpdated")
        html = live.get("htmlCode") or ""
        verify[form_id] = {
            "name": live.get("name"),
            "entryfields": html.count('name="entryfield"') + html.count("name='entryfield'"),
            "stagePrefixed": len(re.findall(r"[A-Za-z][A-Za-z0-9]{10}-[A-Za-z][A-Za-z0-9]{10}-val", html)),
            "lastUpdated": live.get("lastUpdated"),
        }

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    result_path = OUT / f"event_form_layout_repair_result_{stamp}.json"
    result_path.write_text(json.dumps({"backup": str(backup_path), "result": result, "verify": verify}, indent=2))
    print(result_path)


if __name__ == "__main__":
    main()
