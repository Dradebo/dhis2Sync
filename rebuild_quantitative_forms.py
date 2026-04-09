import base64
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/Users/sean/Documents/GitHub/dhis2Sync")
ENV = ROOT / ".env.qa"
OUT = ROOT / "docs/seed-extracted/POCUS workbook_xlsx_xml"
SOURCE_PAYLOAD = OUT / "custom_forms_metadata_payload.json"

TARGET_FORMS = {
    "SqSumwABrtB": ("POC - Form - POC - Quantitative Patient Survey", "u8uTN2UL2cC"),
    "iAx3uBlZHss": ("POC - Form - POC - Quantitative Midwife Survey", "x1b6OtRwhHp"),
}
MARKER_RE = re.compile(r"\[([A-Za-z][A-Za-z0-9]{10})\]")
STYLE_RE = re.compile(r"(<style[^>]*>)(.*?)(</style>)", re.S | re.I)
WIDTH_RULE = ".pocus-custom-form input[name='entryfield'],.pocus-custom-form textarea[name='entryfield'],.pocus-custom-form select[name='entryfield']{width:100%;max-width:100%;box-sizing:border-box;min-width:0;}"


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


def api_post_metadata(payload: dict, import_strategy: str = "UPDATE") -> dict:
    url = f"{BASE}/api/metadata?importStrategy={import_strategy}&mergeMode=REPLACE"
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Authorization", f"Basic {AUTH}")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def load_payload_html() -> dict[str, str]:
    obj = json.loads(SOURCE_PAYLOAD.read_text())
    html_by_id: dict[str, str] = {}
    for form in obj.get("dataEntryForms", []):
        form_id = form.get("id")
        if form_id in TARGET_FORMS:
            html_by_id[form_id] = form.get("htmlCode") or ""
    missing = [form_id for form_id in TARGET_FORMS if not html_by_id.get(form_id)]
    if missing:
        raise RuntimeError(f"Missing marker-backed source html for forms: {', '.join(missing)}")
    return html_by_id


def de_label_map(stage_id: str) -> dict[str, str]:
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


def ensure_width_rule(html: str) -> str:
    match = STYLE_RE.search(html)
    if not match:
        return f"<style>{WIDTH_RULE}</style>{html}"
    existing = match.group(2)
    if WIDTH_RULE in existing:
        return html
    replacement = f"{match.group(1)}{existing}\n{WIDTH_RULE}{match.group(3)}"
    return html[: match.start()] + replacement + html[match.end() :]


def marker_to_input(html: str, stage_id: str, labels: dict[str, str]) -> str:
    def repl(match: re.Match) -> str:
        de_id = match.group(1)
        label = labels.get(de_id, de_id)
        safe_label = json.dumps(f"[ {label} ]")[1:-1]
        safe_title = json.dumps(label)[1:-1]
        return (
            f'<input id="{stage_id}-{de_id}-val" name="entryfield" '
            f'title="{safe_title}" value="{safe_label}"/>'
        )

    return ensure_width_rule(MARKER_RE.sub(repl, html))


def backup_live_forms() -> Path:
    fields = (
        "id,name,htmlCode,lastUpdated,lastUpdatedBy[id,name],"
        "publicAccess,externalAccess,"
        "userGroupAccesses[id,access,userGroup[id,name]],"
        "userAccesses[id,access,user[id,name]]"
    )
    payload = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "forms": [api_get(f"dataEntryForms/{form_id}.json", fields) for form_id in TARGET_FORMS],
    }
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    path = OUT / f"quantitative_form_marker_backup_{stamp}.json"
    path.write_text(json.dumps(payload, indent=2))
    return path


def main() -> None:
    html_by_id = load_payload_html()
    backup_path = backup_live_forms()

    payload_forms = []
    for form_id, (form_name, stage_id) in TARGET_FORMS.items():
        current = api_get(
            f"dataEntryForms/{form_id}.json",
            "id,name,publicAccess,externalAccess,userGroupAccesses[id,access,userGroup[id,name]],userAccesses[id,access,user[id,name]]",
        )
        transformed_html = marker_to_input(html_by_id[form_id], stage_id, de_label_map(stage_id))
        payload_forms.append(
            {
                "id": form_id,
                "name": form_name,
                "htmlCode": transformed_html,
                "publicAccess": current.get("publicAccess"),
                "externalAccess": current.get("externalAccess"),
                "userGroupAccesses": current.get("userGroupAccesses") or [],
                "userAccesses": current.get("userAccesses") or [],
            }
        )

    result = api_post_metadata({"dataEntryForms": payload_forms}, "UPDATE")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    result_path = OUT / f"quantitative_form_marker_rebuild_result_{stamp}.json"
    result_path.write_text(
        json.dumps(
            {
                "backup": str(backup_path),
                "result": result,
                "forms": list(TARGET_FORMS.keys()),
                "source": str(SOURCE_PAYLOAD),
            },
            indent=2,
        )
    )
    print(result_path)


if __name__ == "__main__":
    main()
