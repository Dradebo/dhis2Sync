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

TARGETS = {
    "uqS5woWHHXe": {
        "stageId": "IbTUtwOtAv9",
        "sourceType": "live",
        "sourcePath": None,
        "keepCurrent": True,
    },
    "i0YZ6nO0lVd": {
        "stageId": "tT75nSXNpoz",
        "sourceType": "file",
        "sourcePath": OUT / "ipdcf_form_live_2026-03-12.html",
        "keepCurrent": False,
    },
    "iAx3uBlZHss": {
        "stageId": "x1b6OtRwhHp",
        "sourceType": "file",
        "sourcePath": OUT / "qmws_form_live_2026-03-12.html",
        "keepCurrent": False,
    },
    "SqSumwABrtB": {
        "stageId": "u8uTN2UL2cC",
        "sourceType": "file",
        "sourcePath": OUT / "qps_form_live_2026-03-12.html",
        "keepCurrent": False,
    },
}

MARKER_RE = re.compile(r"\[([A-Za-z][A-Za-z0-9]{10})\]")
STYLE_RE = re.compile(r"(<style[^>]*>)(.*?)(</style>)", re.S | re.I)
WIDTH_RULE = """
.pocus-form input[name='entryfield'],.pocus-form textarea[name='entryfield'],.pocus-form select[name='entryfield'],
.pocus-custom-form input[name='entryfield'],.pocus-custom-form textarea[name='entryfield'],.pocus-custom-form select[name='entryfield']{width:100%;max-width:100%;box-sizing:border-box;min-width:0}
.pocus-form table,.pocus-custom-form table,.pocus-form .pocus-table,.pocus-custom-form .pocus-table{width:100% !important;max-width:100%;min-width:0 !important;table-layout:fixed}
.pocus-form table td:last-child,.pocus-custom-form table td:last-child{width:38%;overflow-wrap:anywhere}
.pocus-form table td:first-child,.pocus-custom-form table td:first-child{width:62%}
.pocus-form table td,.pocus-form table th,.pocus-custom-form table td,.pocus-custom-form table th{overflow-wrap:anywhere;word-break:break-word}
"""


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


def stage_labels(stage_id: str) -> dict[str, str]:
    obj = api_get(
        f"programStages/{stage_id}.json",
        "id,name,programStageDataElements[sortOrder,dataElement[id,name,formName]]",
    )
    out: dict[str, str] = {}
    for row in obj.get("programStageDataElements") or []:
        de = row.get("dataElement") or {}
        de_id = de.get("id")
        if de_id:
            out[de_id] = (de.get("formName") or de.get("name") or de_id).strip()
    return out


def ensure_style(html: str) -> str:
    match = STYLE_RE.search(html)
    if not match:
        return f"<style>{WIDTH_RULE}</style>{html}"
    css = match.group(2)
    if WIDTH_RULE.strip() in css:
        return html
    replacement = f"{match.group(1)}{css}\n{WIDTH_RULE}\n{match.group(3)}"
    return html[: match.start()] + replacement + html[match.end() :]


def marker_to_inputs(html: str, stage_id: str, labels: dict[str, str]) -> str:
    def repl(match: re.Match) -> str:
        de_id = match.group(1)
        label = labels.get(de_id, de_id)
        safe_title = json.dumps(label)[1:-1]
        safe_value = json.dumps(f"[ {label} ]")[1:-1]
        return (
            f'<input id="{stage_id}-{de_id}-val" name="entryfield" '
            f'title="{safe_title}" value="{safe_value}"/>'
        )

    return ensure_style(MARKER_RE.sub(repl, html))


def load_source_html(form_id: str, cfg: dict) -> str:
    if cfg["sourceType"] == "live":
        return api_get(f"dataEntryForms/{form_id}.json", "id,htmlCode").get("htmlCode") or ""
    return Path(cfg["sourcePath"]).read_text(errors="ignore")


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
    path = OUT / f"event_form_structure_restore_backup_{stamp}.json"
    path.write_text(json.dumps(payload, indent=2))
    return path


def main() -> None:
    backup_path = backup_live()
    forms = []
    for form_id, cfg in TARGETS.items():
        current = api_get(
            f"dataEntryForms/{form_id}.json",
            "id,name,htmlCode,publicAccess,externalAccess,userGroupAccesses[id,access,userGroup[id,name]],userAccesses[id,access,user[id,name]]",
        )
        source_html = load_source_html(form_id, cfg)
        repaired = marker_to_inputs(source_html, cfg["stageId"], stage_labels(cfg["stageId"]))
        forms.append(
            {
                "id": form_id,
                "name": current.get("name") or "",
                "htmlCode": repaired,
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
            "markers": len(MARKER_RE.findall(html)),
            "entryfields": html.count('name="entryfield"') + html.count("name='entryfield'"),
            "lastUpdated": live.get("lastUpdated"),
        }

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    result_path = OUT / f"event_form_structure_restore_result_{stamp}.json"
    result_path.write_text(json.dumps({"backup": str(backup_path), "result": result, "verify": verify}, indent=2))
    print(result_path)


if __name__ == "__main__":
    main()
