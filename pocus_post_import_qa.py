#!/usr/bin/env python3
"""
Post-import QA for POCUS metadata using DHIS2 APIs only.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List

try:
    import requests
except ImportError:  # pragma: no cover
    import base64
    import urllib.error
    import urllib.parse
    import urllib.request

    class _FallbackResponse:
        def __init__(self, status: int, text: str, payload: dict | None = None):
            self.status_code = status
            self.text = text
            self._payload = payload

        def json(self):
            if self._payload is not None:
                return self._payload
            import json as _json

            return _json.loads(self.text or "{}")

    class requests:  # type: ignore
        class Session:
            def __init__(self) -> None:
                self.auth = None

            def get(self, url: str, params: dict | None = None, auth: tuple[str, str] | None = None, timeout: int = 60):
                if params:
                    query = urllib.parse.urlencode(params, doseq=True)
                    url = f"{url}?{query}"
                req = urllib.request.Request(url, method="GET")
                if auth is not None:
                    user, password = auth
                    token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
                    req.add_header("Authorization", f"Basic {token}")
                try:
                    with urllib.request.urlopen(req, timeout=timeout) as resp:
                        data = resp.read().decode("utf-8")
                        code = getattr(resp, "status", 200)
                except urllib.error.HTTPError as exc:
                    return _FallbackResponse(exc.code, exc.read().decode("utf-8", errors="replace"))
                except Exception as exc:
                    return _FallbackResponse(0, str(exc))
                return _FallbackResponse(code, data)


UID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]{10}$")
# Live naming has moved between POCUS and POC. Treat both as valid prefixes for discovery/QA.
PERSISTENT_PREFIX_RE = re.compile(r"^\s*POC(?:US)?(\s*-\s*| )", re.IGNORECASE)
DEFAULT_NAME_EXEMPT_TYPES = {"PROGRAMSTAGE"}


def parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    return text in {"1", "true", "t", "yes", "y"}


def normalize(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def prefix_ok(name: str) -> bool:
    return bool(PERSISTENT_PREFIX_RE.match(normalize(name)))


def safe_name(name: Any) -> str:
    return normalize(name)


def list_from_endpoint(payload: Dict[str, Any], endpoint: str) -> List[Dict[str, Any]]:
    if not isinstance(payload, dict):
        return []
    if isinstance(payload.get(endpoint), list):
        return payload.get(endpoint, [])
    if isinstance(payload.get("list"), list):
        return payload.get("list", [])
    if isinstance(payload.get("pager"), dict) and isinstance(payload.get("objects"), list):
        return payload.get("objects", [])
    if isinstance(payload.get("results"), list):
        return payload.get("results", [])
    return []


def extract_total_pages(payload: Dict[str, Any]) -> tuple[int, int]:
    pager = payload.get("pager") if isinstance(payload, dict) else None
    if not isinstance(pager, dict):
        return 1, 1
    page = int(pager.get("page", 1) or 1)
    page_count = int(pager.get("pageCount", page) or page)
    return page, page_count


class ApiClient:
    def __init__(self, base_url: str, username: str, password: str, timeout: int = 60):
        base = base_url.strip().rstrip("/")
        if base.endswith("/api"):
            base = base[:-4]
        self.base_url = base
        self.auth = (username, password)
        self.timeout = timeout
        self.session = requests.Session()

    def get(self, endpoint: str, params: Dict[str, Any] | None = None) -> requests.Response:
        return self.session.get(
            f"{self.base_url}/api/{endpoint}",
            params=params or {},
            auth=self.auth,
            timeout=self.timeout,
        )

    def fetch_all(self, endpoint: str, fields: str, filter_expr: str | None = None, page_size: int = 2000) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        page = 1
        while True:
            params = {
                "fields": fields,
                "paging": "true",
                "page": str(page),
                "pageSize": str(page_size),
            }
            if filter_expr:
                params["filter"] = filter_expr
            response = self.get(endpoint, params=params)
            if response.status_code != 200:
                raise RuntimeError(f"GET {endpoint} failed: {response.status_code} {normalize(response.text)[:240]}")
            payload = response.json()
            items.extend(list_from_endpoint(payload, endpoint))
            current_page, page_count = extract_total_pages(payload)
            if current_page >= page_count:
                break
            page += 1
        return items

    def fetch_by_ids(self, endpoint: str, ids: Iterable[str], fields: str, batch_size: int = 100) -> List[Dict[str, Any]]:
        id_list = [normalize(i) for i in ids if normalize(i)]
        if not id_list:
            return []
        if len(set(id_list)) == 1 and not id_list:
            return []
        merged: List[Dict[str, Any]] = []
        for i in range(0, len(id_list), batch_size):
            batch = id_list[i : i + batch_size]
            params = {
                "filter": f"id:in:[{','.join(batch)}]",
                "fields": fields,
                "paging": "false",
            }
            response = self.get(endpoint, params=params)
            if response.status_code != 200:
                raise RuntimeError(f"GET {endpoint} ids failed: {response.status_code} {normalize(response.text)[:240]}")
            merged.extend(list_from_endpoint(response.json(), endpoint))
        return merged


def add_issue(
    issues: List[Dict[str, Any]],
    severity: str,
    category: str,
    item_type: str,
    item_id: str,
    item_name: str,
    field: str = "",
    expected: Any = "",
    actual: Any = "",
    details: str = "",
) -> None:
    issues.append(
        {
            "severity": severity,
            "category": category,
            "itemType": item_type,
            "itemId": normalize(item_id),
            "itemName": safe_name(item_name),
            "field": field,
            "expected": normalize(expected),
            "actual": normalize(actual),
            "details": details,
        }
    )


def classify_de_bucket(name: str) -> str | None:
    lowered = normalize(name).lower()
    if re.match(r"^\s*pocus\s*-\s*patient", lowered):
        return "patient"
    if re.match(r"^\s*pocus\s*-\s*midwife", lowered):
        return "midwife"
    return None


def collect_duplicate_values(values: List[str]) -> List[str]:
    counts: Dict[str, int] = {}
    for value in values:
        key = normalize(value)
        if not key:
            continue
        counts[key] = counts.get(key, 0) + 1
    return sorted([value for value, count in counts.items() if count > 1])


def add_name_issue(
    issues: List[Dict[str, Any]],
    item_type: str,
    item_id: str,
    item_name: str,
    enforce_prefix: bool,
    category: str,
    expected_prefix: str,
    expected_or_actual: str,
    severity: str = "BLOCKER",
) -> None:
    name = safe_name(item_name)
    if not name:
        add_issue(
            issues,
            "BLOCKER",
            category,
            item_type,
            item_id,
            "",
            "name",
            "non-empty",
            "",
            f"{category} name is empty",
        )
        return
    if enforce_prefix and not prefix_ok(name):
        add_issue(
            issues,
            severity,
            category,
            item_type,
            item_id,
            name,
            "name",
            expected_or_actual,
            name,
            f"Name does not start with '{expected_or_actual}'",
        )


def write_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


def write_csv(path: Path, rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        fields = ["severity", "category", "itemType", "itemId", "itemName", "field", "expected", "actual", "details"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fields})


def program_type_ok(program: Dict[str, Any], expected_type: str | None, expected_without_registration: bool | None) -> bool:
    if expected_type:
        actual_type = normalize(program.get("programType")).upper()
        return actual_type == expected_type.upper()
    if expected_without_registration is not None:
        actual_without = parse_bool(program.get("withoutRegistration"))
        return actual_without == expected_without_registration
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Run POCUS post-import API QA")
    parser.add_argument("--config", default="config.json", help="Path to QA config JSON")
    parser.add_argument("--summary", default="qa_summary.json", help="Path for summary output")
    parser.add_argument("--details", default="qa_details.json", help="Path for detailed JSON output")
    parser.add_argument("--details-csv", default="qa_details.csv", help="Path for detailed CSV output")
    parser.add_argument("--timeout", type=int, default=60, help="API timeout seconds")
    args = parser.parse_args()

    config_path = Path(args.config)
    if not config_path.exists():
        raise SystemExit(f"Missing config file: {config_path}")

    with config_path.open("r", encoding="utf-8") as f:
        config = json.load(f)

    base_url = os.getenv("QA_DHIS2_URL", config.get("base_url", "")).rstrip("/")
    username = os.getenv("QA_DHIS2_USERNAME", config.get("username", ""))
    password = os.getenv("QA_DHIS2_PASSWORD", config.get("password", ""))
    prefix = normalize(config.get("prefix", "POCUS"))
    # Live naming has moved from POCUS -> POC, but older configs may still use "POCUS".
    # Use a discovery prefix that matches both (name:ilike:POC matches POC and POCUS).
    discovery_prefix = "POC" if prefix.strip().upper() == "POCUS" else prefix
    expected_settings = config.get("expected", {})
    event_programs_min_stages = int(expected_settings.get("event_programs_min_stages", 1))
    event_programs_non_repeatable = bool(expected_settings.get("event_programs_non_repeatable", True))
    expected_program_uids = config.get("program_uids", {})
    naming_rules = config.get("naming", {})
    naming_prefix = normalize(naming_rules.get("prefix", "POCUS")) or prefix
    if naming_prefix.strip().upper() == "POCUS":
        naming_prefix = "POC"
    naming_exempt_types = {normalize(t).upper() for t in naming_rules.get("exempt_item_types", ["ProgramStage"])}
    if not naming_exempt_types:
        naming_exempt_types = set(DEFAULT_NAME_EXEMPT_TYPES)
    naming_exempt_ids = {normalize(v) for v in naming_rules.get("exempt_item_ids", []) if normalize(v)}
    naming_severity = normalize(naming_rules.get("severity", "BLOCKER")).upper()
    if naming_severity not in {"BLOCKER", "WARN"}:
        naming_severity = "BLOCKER"

    if not base_url or not username or not password:
        raise SystemExit("Missing base_url / username / password. Provide them in config.json or environment.")

    client = ApiClient(base_url, username, password, timeout=args.timeout)

    print(f"Running QA against {base_url} with prefix '{prefix}' (discovery={discovery_prefix})")
    print(f"Naming rule: prefix '{naming_prefix}' is required for all object names except: {', '.join(sorted(naming_exempt_types)) or 'none'}")

    issues: List[Dict[str, Any]] = []

    checks: Dict[str, Any] = {
        "programsChecked": 0,
        "programStagesChecked": 0,
        "programStageDataElementsChecked": 0,
        "programStageFormsChecked": 0,
        "dataElementsChecked": 0,
        "trackedEntityAttributesChecked": 0,
        "dataSetsChecked": 0,
        "dataSetFormsChecked": 0,
        "optionSetsChecked": 0,
    }

    def should_enforce_name(item_type: str, item_id: str = "") -> bool:
        if normalize(item_type).upper() in naming_exempt_types:
            return False
        if normalize(item_id) in naming_exempt_ids:
            return False
        return True

    def validate_option_reference(item_type: str, item_id: str, item_name: str, payload: Dict[str, Any], target_collection: Dict[str, Any]) -> None:
        option = payload.get("optionSet")
        if not option:
            return
        option_id = normalize(option.get("id"))
        if not UID_RE.match(option_id):
            add_issue(
                issues,
                "BLOCKER",
                "OptionSetRef",
                item_type,
                item_id,
                item_name,
                "optionSet.id",
                "UID regex A-Za-z0-9{11}",
                option_id,
                "optionSet id is not a UID",
            )
        elif option_id not in target_collection:
            add_issue(
                issues,
                "BLOCKER",
                "OptionSetRef",
                item_type,
                item_id,
                item_name,
                "optionSet.id",
                "Existing optionSet id",
                option_id,
                "Referenced optionSet does not exist",
            )

    # Pull metadata
    programs = client.fetch_all(
        "programs",
        "id,name,programType,withoutRegistration,accessLevel,programTrackedEntityAttributes[id,trackedEntityAttribute[id,name,shortName,valueType,optionSet[id,name,code]]],programStages[id,name,repeatable,dataEntryForm[id,name],programStageDataElements[id,sortOrder,dataElement[id,name,code,optionSet[id]],program[id,id]]",
        filter_expr=f"name:ilike:{discovery_prefix}",
        page_size=200,
    )

    data_elements = client.fetch_all(
        "dataElements",
        "id,name,shortName,valueType,optionSet[id,name,code],domainType,aggregationType",
        filter_expr=f"name:ilike:{discovery_prefix}",
        page_size=200,
    )

    tracked_entity_attributes = client.fetch_all(
        "trackedEntityAttributes",
        "id,name,shortName,valueType,optionSet[id,name,code]",
        filter_expr=f"name:ilike:{discovery_prefix}",
        page_size=200,
    )
    tracked_entity_attribute_by_id = {normalize(tea.get("id")): tea for tea in tracked_entity_attributes if isinstance(tea, dict) and tea.get("id")}
    for program in programs:
        for pta in program.get("programTrackedEntityAttributes") or []:
            tea = pta.get("trackedEntityAttribute") if isinstance(pta, dict) else None
            if not isinstance(tea, dict):
                continue
            tea_id = normalize(tea.get("id"))
            if not tea_id:
                continue
            tracked_entity_attribute_by_id[tea_id] = tea

    tracked_entity_attributes = list(tracked_entity_attribute_by_id.values())

    data_sets = client.fetch_all(
        "dataSets",
        "id,name,shortName,dataEntryForm[id,name],dataSetElements[dataElement[id,name,code,optionSet[id,name,code]]]",
        filter_expr=f"name:ilike:{discovery_prefix}",
        page_size=200,
    )

    # Pull all linked DEs explicitly because live stages can legally reuse non-prefixed DEs.
    referenced_data_element_ids = set()
    for program in programs:
        for stage in program.get("programStages") or []:
            for stage_de in stage.get("programStageDataElements") or []:
                data_element = stage_de.get("dataElement") if isinstance(stage_de, dict) else None
                if not isinstance(data_element, dict):
                    continue
                data_element_id = normalize(data_element.get("id"))
                if UID_RE.match(data_element_id):
                    referenced_data_element_ids.add(data_element_id)
    for data_set in data_sets:
        for data_set_element in data_set.get("dataSetElements") or []:
            data_element = data_set_element.get("dataElement") if isinstance(data_set_element, dict) else None
            if not isinstance(data_element, dict):
                continue
            data_element_id = normalize(data_element.get("id"))
            if UID_RE.match(data_element_id):
                referenced_data_element_ids.add(data_element_id)

    data_element_by_id = {normalize(de.get("id")): de for de in data_elements if isinstance(de, dict) and de.get("id")}
    missing_referenced_data_elements = sorted(referenced_data_element_ids - set(data_element_by_id.keys()))
    for entry in client.fetch_by_ids(
        "dataElements",
        missing_referenced_data_elements,
        "id,name,shortName,valueType,optionSet[id,name,code],domainType,aggregationType",
    ):
        data_element_id = normalize(entry.get("id"))
        if data_element_id:
            data_element_by_id[data_element_id] = entry
    data_elements = list(data_element_by_id.values())

    option_sets_by_name = client.fetch_all(
        "optionSets",
        "id,name,code,valueType,options[id,code,name]",
        filter_expr=f"name:ilike:{prefix}",
        page_size=200,
    )
    option_set_by_id = {normalize(o["id"]): o for o in option_sets_by_name if isinstance(o, dict) and o.get("id")}

    # Fetch all option sets referenced by DEs/TEAs even when they are not name-prefixed
    referenced_option_ids = set()
    for de in data_elements:
        option = de.get("optionSet")
        if option:
            option_id = normalize(option.get("id"))
            if UID_RE.match(option_id):
                referenced_option_ids.add(option_id)
    for tea in tracked_entity_attributes:
        option = tea.get("optionSet")
        if option:
            option_id = normalize(option.get("id"))
            if UID_RE.match(option_id):
                referenced_option_ids.add(option_id)
    referenced_option_ids = sorted(referenced_option_ids - set(option_set_by_id.keys()))
    extra_option_sets = client.fetch_by_ids("optionSets", referenced_option_ids, "id,name,code,valueType,options[id,code,name]")
    for entry in extra_option_sets:
        option_set_by_id[normalize(entry.get("id"))] = entry

    # Discovery checks: Data Elements
    for de in data_elements:
        checks["dataElementsChecked"] += 1
        de_id = de.get("id", "")
        de_name = de.get("name", "")
        add_name_issue(
            issues,
            "DataElement",
            de_id,
            de_name,
            should_enforce_name("DataElement", de_id),
            "Naming",
            naming_prefix,
            naming_prefix,
            naming_severity,
        )
        if not safe_name(de.get("shortName")):
            add_issue(
                issues,
                "BLOCKER",
                "ShortName",
                "DataElement",
                de_id,
                de_name,
                "shortName",
                "non-empty",
                "",
                "Data element shortName is empty",
            )
        validate_option_reference("DataElement", de_id, de_name, de, option_set_by_id)

    short_names = [safe_name(de.get("shortName")) for de in data_elements if safe_name(de.get("shortName"))]
    for dup in collect_duplicate_values(short_names):
        add_issue(
            issues,
            "BLOCKER",
            "ShortName",
            "DataElement",
            "",
            "",
            "shortName",
            "unique",
            dup,
            f"Duplicate shortName across POCUS data elements: {dup}",
        )

    # Discovery checks: Tracked entity attributes
    for tea in tracked_entity_attributes:
        checks["trackedEntityAttributesChecked"] += 1
        tea_id = tea.get("id", "")
        tea_name = tea.get("name", "")
        add_name_issue(
            issues,
            "TrackedEntityAttribute",
            tea_id,
            tea_name,
            should_enforce_name("TrackedEntityAttribute", tea_id),
            "Naming",
            naming_prefix,
            naming_prefix,
            naming_severity,
        )
        if not safe_name(tea.get("shortName")):
            add_issue(
                issues,
                "BLOCKER",
                "ShortName",
                "TrackedEntityAttribute",
                tea_id,
                tea_name,
                "shortName",
                "non-empty",
                "",
                "Tracked entity attribute shortName is empty",
            )
        validate_option_reference("TrackedEntityAttribute", tea_id, tea_name, tea, option_set_by_id)

    tea_short_names = [safe_name(tea.get("shortName")) for tea in tracked_entity_attributes if safe_name(tea.get("shortName"))]
    for dup in collect_duplicate_values(tea_short_names):
        add_issue(
            issues,
            "BLOCKER",
            "ShortName",
            "TrackedEntityAttribute",
            "",
            "",
            "shortName",
            "unique",
            dup,
            f"Duplicate shortName across POCUS tracked entity attributes: {dup}",
        )

    # Discovery checks: Option sets
    for opt in option_sets_by_name:
        checks["optionSetsChecked"] += 1
        option_id = opt.get("id", "")
        option_name = opt.get("name", "")
        add_name_issue(
            issues,
            "OptionSet",
            option_id,
            option_name,
            should_enforce_name("OptionSet", option_id),
            "Naming",
            naming_prefix,
            naming_prefix,
            naming_severity,
        )
        opts = opt.get("options") or []
        if not opts:
            add_issue(
                issues,
                "BLOCKER",
                "OptionSet",
                "OptionSet",
                option_id,
                option_name,
                "options",
                "non-empty",
                "",
                "No options found",
            )
            continue
        option_codes = [normalize(o.get("code")) for o in opts if normalize(o.get("code"))]
        option_names = [safe_name(o.get("name")) for o in opts if safe_name(o.get("name"))]
        for dup in collect_duplicate_values(option_codes):
            add_issue(
                issues,
                "BLOCKER",
                "OptionSetOptions",
                "OptionSet",
                option_id,
                option_name,
                "options.code",
                "unique",
                dup,
                f"Duplicate option code in optionSet {option_id}: {dup}",
            )
        for dup in collect_duplicate_values(option_names):
            add_issue(
                issues,
                "BLOCKER",
                "OptionSetOptions",
                "OptionSet",
                option_id,
                option_name,
                "options.name",
                "unique",
                dup,
                f"Duplicate option name in optionSet {option_id}: {dup}",
            )

    # Discovery checks: Data sets
    for ds in data_sets:
        checks["dataSetsChecked"] += 1
        ds_id = ds.get("id", "")
        ds_name = ds.get("name", "")
        ds_form = ds.get("dataEntryForm") if isinstance(ds, dict) else None
        checks["dataSetFormsChecked"] += 1
        if not isinstance(ds_form, dict) or not normalize(ds_form.get("id")):
            add_issue(
                issues,
                "BLOCKER",
                "DataSetForm",
                "DataSet",
                ds_id,
                ds_name,
                "dataEntryForm.id",
                "non-empty",
                "",
                "DataSet has no dataEntryForm linked",
            )
        add_name_issue(
            issues,
            "DataSet",
            ds_id,
            ds_name,
            should_enforce_name("DataSet", ds_id),
            "Naming",
            naming_prefix,
            naming_prefix,
            naming_severity,
        )

        ds_elements = ds.get("dataSetElements") or []
        if not ds_elements:
            add_issue(
                issues,
                "WARN",
                "DataSet",
                "DataSet",
                ds_id,
                ds_name,
                "dataSetElements",
                "non-empty",
                "",
                "DataSet has no DataSetElements",
            )
            continue

        ds_de_ids: List[str] = []
        for dse in ds_elements:
            if not isinstance(dse, dict):
                continue
            de = dse.get("dataElement") or {}
            de_id = normalize(de.get("id"))
            if de_id:
                ds_de_ids.append(de_id)
            else:
                add_issue(
                    issues,
                    "BLOCKER",
                    "DataSetElements",
                    "DataSet",
                    ds_id,
                    ds_name,
                    "dataElement.id",
                    "UID",
                    "",
                    "Missing dataElement reference",
                )

        ds_unique_de_ids = set(ds_de_ids)
        for dup in collect_duplicate_values(ds_de_ids):
            add_issue(
                issues,
                "WARN",
                "DataSetElements",
                "DataSet",
                ds_id,
                ds_name,
                "dataSetElements.dataElement.id",
                "unique",
                dup,
                f"Duplicate DataSetElement dataElement mapping in {ds_id}",
            )
        for de_id in ds_unique_de_ids:
            if de_id and de_id not in {normalize(d.get("id")) for d in data_elements if d.get("id")}:
                add_issue(
                    issues,
                    "WARN",
                    "CrossLink",
                    "DataSet",
                    ds_id,
                    ds_name,
                    "dataElement.id",
                    "Existing DE exists in imported scope",
                    de_id,
                    f"DataSetDataElement reference not found in fetched POCUS DataElement list",
                )

    # Program checks (presence, stage layout, DE mapping)
    program_by_id = {normalize(p.get("id")): p for p in programs if isinstance(p, dict) and p.get("id")}
    checks["programsChecked"] = len(program_by_id)
    checks["programStagesChecked"] = 0
    checks["programStageDataElementsChecked"] = 0
    de_id_lookup = {normalize(de.get("id")) for de in data_elements if de.get("id")}
    de_id_by_name_bucket: Dict[str, str] = {normalize(de.get("id")): classify_de_bucket(safe_name(de.get("name")) or "") for de in data_elements}
    patient_expected_set = {de_id for de_id, bucket in de_id_by_name_bucket.items() if bucket == "patient"}
    midwife_expected_set = {de_id for de_id, bucket in de_id_by_name_bucket.items() if bucket == "midwife"}

    uid_to_role = {normalize(uid): role for role, uid in expected_program_uids.items()}
    for role, uid in expected_program_uids.items():
        if normalize(uid) not in program_by_id:
            add_issue(
                issues,
                "BLOCKER",
                "Program",
                "Program",
                role,
                uid,
                "id",
                "exists",
                "missing",
                f"Expected program '{role}' ({uid}) not found in discovered programs",
            )

    for program_uid, p in program_by_id.items():
        program_name = safe_name(p.get("name"))
        add_name_issue(
            issues,
            "Program",
            program_uid,
            program_name,
            should_enforce_name("Program", program_uid),
            "Naming",
            naming_prefix,
            naming_prefix,
            naming_severity,
        )

        program_type = normalize(p.get("programType"))
        without_reg = parse_bool(p.get("withoutRegistration"))
        stages = p.get("programStages") or []
        if isinstance(stages, list):
            checks["programStagesChecked"] += len(stages)
        else:
            stages = []
        role_hint = uid_to_role.get(program_uid, "")

        program_stage_de_ids: List[str] = []
        for stage in stages:
            checks["programStageDataElementsChecked"] += 1
            checks["programStageFormsChecked"] += 1
            stage_id = normalize(stage.get("id"))
            stage_name = safe_name(stage.get("name"))
            stage_form = stage.get("dataEntryForm") if isinstance(stage, dict) else None
            if not isinstance(stage_form, dict) or not normalize(stage_form.get("id")):
                add_issue(
                    issues,
                    "BLOCKER",
                    "ProgramStageForm",
                    "ProgramStage",
                    stage_id,
                    stage_name,
                    "dataEntryForm.id",
                    "non-empty",
                    "",
                    "Program stage has no dataEntryForm linked",
                )

            stage_links = stage.get("programStageDataElements") or []
            if not isinstance(stage_links, list):
                stage_links = []

            if len(stage_links) < 1:
                add_issue(
                    issues,
                    "BLOCKER",
                    "ProgramStages",
                    "ProgramStage",
                    stage_id,
                    stage_name,
                    "programStageDataElements.length",
                    ">=1",
                    "0",
                    "Stage has no data elements",
                )
                continue

            seen_de_ids: List[str] = []
            for link in stage_links:
                if not isinstance(link, dict):
                    continue
                de = link.get("dataElement") or {}
                de_id = normalize(de.get("id"))
                if de_id:
                    seen_de_ids.append(de_id)
                    program_stage_de_ids.append(de_id)
                else:
                    add_issue(
                        issues,
                        "BLOCKER",
                        "ProgramStages",
                        "ProgramStageDataElement",
                        f"{stage_id}/{link.get('id', '')}",
                        stage_name,
                        "dataElement.id",
                        "UID",
                        "",
                        "Missing dataElement in stage link",
                    )

            for dup in collect_duplicate_values(seen_de_ids):
                add_issue(
                    issues,
                    "WARN",
                    "ProgramStages",
                    "ProgramStage",
                    stage_id,
                    stage_name,
                    "programStageDataElements.dataElement.id",
                    "unique",
                    dup,
                    f"Duplicate DE link in stage {stage_id}",
                )

            for de_id in set(seen_de_ids):
                if de_id not in de_id_lookup:
                    add_issue(
                        issues,
                        "BLOCKER",
                        "CrossLink",
                        "ProgramStageDataElement",
                        stage_id,
                        stage_name,
                        "dataElement.id",
                        "Referenced DE exists",
                        de_id,
                        f"DE {de_id} not found in fetched DE list",
                    )

        if without_reg or program_type.upper() == "WITHOUT_REGISTRATION":
            if event_programs_non_repeatable and any(parse_bool(s.get("repeatable")) for s in stages):
                for stage in stages:
                    if parse_bool(stage.get("repeatable")):
                        add_issue(
                            issues,
                            "BLOCKER",
                            "ProgramStages",
                            "ProgramStage",
                            stage.get("id", ""),
                            stage.get("name", ""),
                            "repeatable",
                            "false",
                            "true",
                            "Event stage expected non-repeatable",
                        )

            if len(stages) < event_programs_min_stages:
                add_issue(
                    issues,
                    "BLOCKER",
                    "ProgramStages",
                    "Program",
                    program_uid,
                    program_name,
                    "programStages.length",
                    f">= {event_programs_min_stages}",
                    len(stages),
                    "Event program has too few stages",
                )

            if len(stages) > 1:
                add_issue(
                    issues,
                    "WARN",
                    "ProgramStages",
                    "Program",
                    program_uid,
                    program_name,
                    "programStages.length",
                    "1",
                    len(stages),
                    "Event program has more than one stage",
                )

            if role_hint in {"quant_patient", "quant_midwife"}:
                expected_set = patient_expected_set if role_hint == "quant_patient" else midwife_expected_set
                if expected_set:
                    actual_de_ids = set(program_stage_de_ids)
                    missing = sorted(expected_set - actual_de_ids)
                    extra = sorted(actual_de_ids - expected_set)
                    if missing:
                        add_issue(
                            issues,
                            "BLOCKER",
                            "ProgramStageMapping",
                            "Program",
                            program_uid,
                            program_name,
                            "programStageDataElements.dataElement.id",
                            f"expectedSetSize={len(expected_set)}",
                            f"actualSize={len(actual_de_ids)}",
                            f"Missing DE IDs from stage: {', '.join(missing)}",
                        )
                    if extra:
                        add_issue(
                            issues,
                            "BLOCKER",
                            "ProgramStageMapping",
                            "Program",
                            program_uid,
                            program_name,
                            "programStageDataElements.dataElement.id",
                            f"subset expected",
                            f"extra={len(extra)}",
                            f"Extra DE IDs in stage: {', '.join(extra)}",
                        )

            continue

        if role_hint == "tracker" and program_type and program_type.upper() != "WITH_REGISTRATION":
            add_issue(
                issues,
                "BLOCKER",
                "ProgramType",
                "Program",
                program_uid,
                program_name,
                "programType",
                "WITH_REGISTRATION",
                program_type,
                "Configured tracker program is not WITH_REGISTRATION",
            )
        elif program_type and program_type.upper() not in {"WITH_REGISTRATION", "WITHOUT_REGISTRATION"}:
            add_issue(
                issues,
                "WARN",
                "ProgramType",
                "Program",
                program_uid,
                program_name,
                "programType",
                "WITH_REGISTRATION or WITHOUT_REGISTRATION",
                program_type,
                "Unrecognized program type",
            )

    # Validate explicit stage IDs configured by registry (does not require POCUS name prefix)
    for stage_alias, stage_uid in config.get("program_stage_uids", {}).items():
        stage_uid = normalize(stage_uid)
        if not stage_uid:
            continue
        stage_response = client.get(f"programStages/{stage_uid}", params={"fields": "id,name,program[id,name]"})
        if stage_response.status_code != 200:
            add_issue(
                issues,
                "BLOCKER",
                "ProgramStage",
                "ProgramStage",
                stage_alias,
                stage_uid,
                "id",
                "exists",
                "missing",
                f"Expected program stage '{stage_alias}' ({stage_uid}) not found",
            )
            continue

        stage_payload = stage_response.json()
        if not isinstance(stage_payload, dict):
            add_issue(
                issues,
                "BLOCKER",
                "ProgramStage",
                "ProgramStage",
                stage_alias,
                stage_uid,
                "id",
                "object",
                "non-dict",
                "Unexpected API response",
            )
            continue

        stage_name = safe_name(stage_payload.get("name"))
        if not stage_name:
            add_issue(
                issues,
                "BLOCKER",
                "Naming",
                "ProgramStage",
                stage_uid,
                stage_name,
                "name",
                "non-empty",
                "",
                f"Configured stage '{stage_alias}' has empty name",
            )

        parent_program = stage_payload.get("program")
        if not isinstance(parent_program, dict) or not parent_program.get("id"):
            add_issue(
                issues,
                "BLOCKER",
                "ProgramStage",
                "ProgramStage",
                stage_uid,
                stage_name,
                "program.id",
                "present",
                "missing",
                f"Configured stage '{stage_alias}' has no parent program",
            )

    blocker_count = sum(1 for i in issues if i["severity"] == "BLOCKER")
    warning_count = sum(1 for i in issues if i["severity"] == "WARN")

    summary = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "baseUrl": base_url,
        "prefix": naming_prefix,
        "programsDiscovered": len(program_by_id),
        "dataElementsDiscovered": len(data_elements),
        "trackedEntityAttributesDiscovered": len(tracked_entity_attributes),
        "dataSetsDiscovered": len(data_sets),
        "optionSetsDiscovered": len(option_set_by_id),
        "checks": checks,
        "totals": {
            "issues": len(issues),
            "blockers": blocker_count,
            "warnings": warning_count,
        },
        "status": "PASS" if blocker_count == 0 else "FAIL",
        "topChecks": {
            "programsWithMissing": sum(1 for p in issues if p["category"] == "Program" and p["severity"] == "BLOCKER"),
            "programsWithStageIssues": sum(1 for p in issues if p["category"] == "ProgramStages" and p["severity"] == "BLOCKER"),
            "deOptionIssues": sum(1 for p in issues if p["category"] in {"OptionSetRef", "OptionSet", "OptionSetOptions"} and p["severity"] == "BLOCKER"),
            "shortNameIssues": sum(1 for p in issues if p["category"] == "ShortName" and p["severity"] == "BLOCKER"),
            "namingIssues": sum(1 for p in issues if p["category"] == "Naming"),
            "mappingIssues": sum(1 for p in issues if p["category"] == "ProgramStageMapping"),
            "crossLinkIssues": sum(1 for p in issues if p["category"] == "CrossLink"),
            "dataSetIssues": sum(1 for p in issues if p["category"] == "DataSet"),
            "optionSetIssues": sum(1 for p in issues if p["category"] == "OptionSet"),
        },
    }

    qa_summary_path = Path(args.summary)
    qa_details_path = Path(args.details)
    qa_details_csv_path = Path(args.details_csv)
    write_json(qa_summary_path, summary)
    write_json(qa_details_path, {"issues": issues, "summary": summary})
    write_csv(qa_details_csv_path, issues)

    print(f"qa_summary.json -> {qa_summary_path}")
    print(f"qa_details.json -> {qa_details_path}")
    print(f"qa_details.csv -> {qa_details_csv_path}")
    print(
        "\nChecks: "
        f"programs={checks['programsChecked']}, stages={checks['programStagesChecked']}, "
        f"programStageDataElements={checks['programStageDataElementsChecked']}, "
        f"programStageForms={checks['programStageFormsChecked']}, dataSetForms={checks['dataSetFormsChecked']}, "
        f"dataElements={checks['dataElementsChecked']}, trackedEntityAttributes={checks['trackedEntityAttributesChecked']}, "
        f"dataSets={checks['dataSetsChecked']}, optionSets={checks['optionSetsChecked']}"
    )
    print(f"Result: {summary['status']}, blockers={blocker_count}, warnings={warning_count}, issues={len(issues)}")

    for issue in issues:
        if issue["severity"] == "BLOCKER":
            print(
                f"[BLOCKER] {issue['category']} | {issue['itemType']} {issue['itemId']} {issue['itemName']} "
                f"({issue['field']}: expected={issue['expected']} actual={issue['actual']}) -> {issue['details']}"
            )
    for issue in issues:
        if issue["severity"] == "WARN":
            print(
                f"[WARN] {issue['category']} | {issue['itemType']} {issue['itemId']} {issue['itemName']} "
                f"({issue['field']}: expected={issue['expected']} actual={issue['actual']}) -> {issue['details']}"
            )

    return 0 if blocker_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
