#!/usr/bin/env python3
"""
QA script for POCUS seed metadata.

Compares expected metadata artifacts exported into seed CSVs with what currently
exists in a DHIS2 instance.
"""

from __future__ import annotations

import argparse
import csv
import re
import json
import os
import sys
from difflib import SequenceMatcher
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List

try:
    import requests
except ImportError:  # pragma: no cover
    import base64
    import json as _json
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
            return _json.loads(self.text or "{}")

    class requests:  # type: ignore
        class Session:
            def __init__(self) -> None:
                self.auth = None

            @staticmethod
            def _build_request(url: str, auth: tuple[str, str] | None = None, params: dict | None = None):
                if params:
                    query = urllib.parse.urlencode(params, doseq=True)
                    url = f"{url}?{query}"
                req = urllib.request.Request(url, method="GET")
                if auth is not None:
                    user, password = auth
                    token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
                    req.add_header("Authorization", f"Basic {token}")
                return req

            def get(self, url: str, params: dict | None = None, auth: tuple[str, str] | None = None, timeout: int = 60):
                request = self._build_request(url, auth=auth, params=params)
                try:
                    with urllib.request.urlopen(request, timeout=timeout) as resp:
                        data = resp.read().decode("utf-8")
                        code = getattr(resp, "status", 200)
                except urllib.error.HTTPError as exc:
                    err = exc.read().decode("utf-8", errors="replace")
                    return _FallbackResponse(exc.code, err)
                except Exception as exc:
                    return _FallbackResponse(0, str(exc))
                return _FallbackResponse(code, data)


def env(name: str, default: str | None = None) -> str:
    return os.getenv(name, default)


def parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    text = str(value).strip().lower()
    return text in {"1", "true", "t", "yes", "on", "y"}


def normalise_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        if int(value) == value:
            return str(int(value))
        return str(value)
    return str(value).strip()


def normalize_for_match(value: Any) -> str:
    text = normalise_value(value).lower()
    text = re.sub(r"[^a-z0-9\s]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def normalize_pocus_name(text: str) -> str:
    stripped = normalize_for_match(text)
    return re.sub(r"^pocus\s*[-:]*\s*", "", stripped).strip()


def read_csv_rows(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    return rows


def load_expected(seed_dir: Path) -> Dict[str, Any]:
    def csv_text(row: Dict[str, str], key: str) -> str:
        value = row.get(key)
        return "" if value is None else str(value).strip()

    expected = {
        "dataElements": {},
        "programs": {},
        "programStages": {},
        "trackedEntityAttributes": {},
        "dataSets": {},
        "optionSets": {},
        "programStageDataElements": [],
        "deCodeToUid": {},
        "ids": [],
    }

    de_rows = read_csv_rows(seed_dir / "Data Elements.csv")
    for row in de_rows:
        uid = csv_text(row, "UID")
        if not uid:
            continue
        code = csv_text(row, "code")
        payload = {
            "name": csv_text(row, "Name"),
            "shortName": csv_text(row, "Short Name"),
            "domainType": csv_text(row, "Domain Type"),
            "valueType": csv_text(row, "Value Type"),
            "aggregationType": csv_text(row, "Aggregation Type"),
            "zeroIsSignificant": parse_bool(row.get("zeroIsSignificant", "")),
            "code": csv_text(row, "code"),
            "optionSetCode": csv_text(row, "Option Set"),
            "code": code,
        }
        expected["dataElements"][uid] = payload
        if code:
            expected["deCodeToUid"][code] = uid

    program_rows = read_csv_rows(seed_dir / "Program.csv")
    for row in program_rows:
        uid = csv_text(row, "Program UID")
        if not uid:
            continue
        expected["programs"][uid] = {
            "name": csv_text(row, "Program name"),
            "shortName": csv_text(row, "Program Short Name"),
            "programType": csv_text(row, "Program Type"),
            "trackedEntityType": csv_text(row, "Tracked Entity UID"),
            "displayFrontPageList": parse_bool(row.get("Display front page list", "")),
            "firstStageOnRegistration": csv_text(row, "First stage on registration"),
            "enrollmentDateLabel": csv_text(row, "Enrollment Date Description"),
            "showIncidentDate": parse_bool(row.get("Show incidence", "")),
        }

    stage_rows = read_csv_rows(seed_dir / "Program stages.csv")
    for row in stage_rows:
        uid = csv_text(row, "id")
        if not uid:
            continue
        expected["programStages"][uid] = {
            "name": csv_text(row, "name"),
            "description": csv_text(row, "description"),
            "programId": csv_text(row, "program-id"),
            "programName": csv_text(row, "program-name"),
            "sortOrder": int(row.get("sortOrder", "0") or 0),
            "executionDateLabel": csv_text(row, "executionDateLabel"),
            "repeatable": parse_bool(row.get("repeatable", "")),
            "generatedByEnrollmentDate": parse_bool(row.get("generatedByEnrollmentDate", "")),
            "validationStrategy": csv_text(row, "validationStrategy"),
            "displayGenerateEventBox": parse_bool(row.get("displayGenerateEventBox", "")),
            "autoGenerateEvent": parse_bool(row.get("autoGenerateEvent", "")),
        }

    tea_rows = read_csv_rows(seed_dir / "Tracked Entity Attributes.csv")
    for row in tea_rows:
        uid = csv_text(row, "UID")
        if not uid:
            continue
        expected["trackedEntityAttributes"][uid] = {
            "name": csv_text(row, "Name"),
            "shortName": csv_text(row, "Short Name"),
            "formName": csv_text(row, "Form Name"),
            "aggregationType": csv_text(row, "Aggregation Type"),
            "valueType": csv_text(row, "Value Type"),
            "optionSetCode": csv_text(row, "Option Set"),
        }

    option_rows = read_csv_rows(seed_dir / "OptionSets.csv")
    for row in option_rows:
        set_uid = csv_text(row, "OptionSetUID")
        if not set_uid:
            continue
        option_set = expected["optionSets"].setdefault(
            set_uid,
            {
                "name": csv_text(row, "OptionSetName"),
                "code": csv_text(row, "OptionSetCode"),
                "valueType": csv_text(row, "Option Set Value Type"),
                "options": [],
            },
        )
        option_uid = csv_text(row, "OptionUID")
        if option_uid:
            option_set["options"].append(
                {
                    "id": option_uid,
                    "name": csv_text(row, "OptionName"),
                    "code": csv_text(row, "OptionCode"),
                }
            )

    dataset_rows = read_csv_rows(seed_dir / "DataSets.csv")
    for row in dataset_rows:
        uid = csv_text(row, "dataSet-id")
        if not uid or uid.lower() == "dataset-id":
            continue
        if not uid:
            continue
        dataset_name = csv_text(row, "dataSet-name")
        period_type = csv_text(row, "periodType")
        code = csv_text(row, "code")
        if not period_type and (not code.startswith("DS_") or dataset_name.startswith("DE_") or dataset_name.lower().startswith("dataelement")):
            continue
        expected["dataSets"][uid] = {
            "name": dataset_name,
            "shortName": csv_text(row, "shortName"),
            "code": code,
            "periodType": csv_text(row, "periodType"),
            "categoryCombo": csv_text(row, "categoryCombo"),
            "expiryDays": int(row.get("expiryDays", "0") or 0),
            "openFuturePeriods": int(row.get("openFuturePeriods", "0") or 0),
        }

    pse_rows = read_csv_rows(seed_dir / "ProgramStageDataElements.csv")
    for row in pse_rows:
        expected["programStageDataElements"].append(
            {
                "programStageId": csv_text(row, "programStage-id"),
                "programStageName": csv_text(row, "programStage-name"),
                "dataElementCode": csv_text(row, "dataElement-code"),
                "compulsory": parse_bool(row.get("compulsory", "")),
                "sortOrder": int(row.get("sortOrder", "0") or 0),
            }
        )

    ids_path = seed_dir / "IDs.csv"
    if ids_path.exists():
        with ids_path.open(encoding="utf-8-sig") as f:
            expected["ids"] = [line.strip() for line in f if line.strip()]

    return expected


class ApiClient:
    def __init__(self, url: str, username: str, password: str, timeout: int = 60):
        self.base_url = url.rstrip("/")
        if self.base_url.endswith("/api"):
            self.base_url = self.base_url[:-4]
        self.auth = (username, password)
        self.timeout = timeout
        self.session = requests.Session()

    def get(self, endpoint: str, params: Dict[str, str] | None = None) -> requests.Response:
        response = self.session.get(
            f"{self.base_url}/api/{endpoint}",
            auth=self.auth,
            params=params or {},
            timeout=self.timeout,
        )
        return response

    @staticmethod
    def _extract_collection(payload: Any, endpoint: str) -> List[Dict[str, Any]]:
        if not isinstance(payload, dict):
            return []
        if isinstance(payload.get(endpoint), list):
            return payload.get(endpoint, [])
        if isinstance(payload.get("list"), list):
            return payload.get("list", [])
        if isinstance(payload.get("results"), list):
            return payload.get("results", [])
        if isinstance(payload.get("objects"), list):
            return payload.get("objects", [])
        return []

    def fetch_all(self, endpoint: str, fields: str, filter_expr: str | None = None, page_size: int = 2000) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        page = 1
        while True:
            params: Dict[str, str] = {
                "fields": fields,
                "paging": "true",
                "page": str(page),
                "pageSize": str(page_size),
            }
            if filter_expr:
                params["filter"] = filter_expr
            response = self.get(endpoint, params=params)
            if response.status_code != 200:
                raise RuntimeError(f"{endpoint} list: {response.status_code} -> {response.text}")
            payload = response.json()
            batch = self._extract_collection(payload, endpoint)
            if not isinstance(batch, list):
                break
            items.extend(batch)

            pager = payload.get("pager", {})
            page_count = int(pager.get("pageCount") or page)
            current_page = int(pager.get("page") or page)
            if current_page >= page_count:
                break
            page += 1
        return items

    def fetch_by_ids(
        self, endpoint: str, ids: Iterable[str], fields: str, batch_size: int = 100
    ) -> Dict[str, Dict[str, Any]]:
        id_list = [i for i in dict.fromkeys([str(i).strip() for i in ids if str(i).strip()])]
        result: Dict[str, Dict[str, Any]] = {}
        if not id_list:
            return result

        for i in range(0, len(id_list), batch_size):
            batch = id_list[i : i + batch_size]
            filters = f"id:in:[{','.join(batch)}]"
            response = self.get(endpoint, params={"filter": filters, "fields": fields, "paging": "false"})
            if response.status_code != 200:
                raise RuntimeError(f"{endpoint}: {response.status_code} -> {response.text}")
            payload = response.json()
            key = endpoint
            data = payload.get(key, [])
            for obj in data:
                uid = obj.get("id")
                if uid:
                    result[uid] = obj
        return result

    def fetch_by_ids_with_nested(self, endpoint: str, ids: Iterable[str], fields: str) -> Dict[str, Dict[str, Any]]:
        return self.fetch_by_ids(endpoint, ids, fields, batch_size=50)


def compare_record(expected: Dict[str, Any], actual: Dict[str, Any], field_pairs: List[tuple[str, str]]) -> List[Dict[str, str]]:
    mismatches: List[Dict[str, str]] = []
    for expected_key, actual_key in field_pairs:
        exp_value = expected.get(expected_key)
        act_value = actual.get(actual_key)
        if normalise_value(exp_value) != normalise_value(act_value):
            mismatches.append(
                {
                    "field": expected_key,
                    "expected": normalise_value(exp_value),
                    "actual": normalise_value(act_value),
                }
            )
    return mismatches


def validate_collection(
    label: str,
    expected: Dict[str, Dict[str, Any]],
    actual: Dict[str, Dict[str, Any]],
    field_pairs: List[tuple[str, str]],
) -> Dict[str, Any]:
    present = []
    missing = []
    mismatches = []

    for uid, exp_row in expected.items():
        act_row = actual.get(uid)
        if not act_row:
            missing.append(uid)
            continue
        row = {
            "id": uid,
            "differences": compare_record(exp_row, act_row, field_pairs),
        }
        if row["differences"]:
            mismatches.append(row)
        present.append(uid)

    extras = [uid for uid in actual.keys() if uid not in expected]
    return {
        "label": label,
        "expectedCount": len(expected),
        "actualCount": len(actual),
        "presentCount": len(present),
        "missingCount": len(missing),
        "missingIds": sorted(missing),
        "mismatches": mismatches,
        "extraCount": len(extras),
        "extraIds": sorted(extras),
    }


def compare_option_sets(expected_sets: Dict[str, Dict[str, Any]], actual_sets: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    result = validate_collection(
        "optionSets",
        expected_sets,
        actual_sets,
        [
            ("name", "name"),
            ("code", "code"),
            ("valueType", "valueType"),
        ],
    )

    for uid, exp_set in expected_sets.items():
        act_set = actual_sets.get(uid)
        if not act_set:
            continue

        exp_options = {o.get("code", "").strip(): o for o in exp_set.get("options", []) if o.get("code", "").strip()}
        act_options = {o.get("code", "").strip(): o for o in act_set.get("options", []) if o.get("code", "").strip()}
        missing_options = [code for code in exp_options.keys() if code not in act_options]
        extra_options = [code for code in act_options.keys() if code not in exp_options]
        if missing_options or extra_options:
            result.setdefault("optionSetDifferences", []).append(
                {
                    "id": uid,
                    "expectedCode": exp_set.get("code", ""),
                    "expectedOptionCount": len(exp_options),
                    "actualOptionCount": len(act_options),
                    "missingOptionCodes": sorted(missing_options),
                    "extraOptionCodes": sorted(extra_options),
                }
            )

    return result


def compare_program_stage_data_elements(
    links: List[Dict[str, Any]],
    stage_data: Dict[str, Dict[str, Any]],
    de_code_to_uid: Dict[str, str],
) -> Dict[str, Any]:
    expected_by_stage: Dict[str, Dict[str, Dict[str, Any]]] = defaultdict(dict)
    for item in links:
        stage_id = item.get("programStageId", "").strip()
        code = item.get("dataElementCode", "").strip()
        if not stage_id or not code:
            continue
        de_uid = de_code_to_uid.get(code)
        expected_by_stage[stage_id][code] = {
            "dataElementUid": de_uid,
            "compulsory": item.get("compulsory"),
            "sortOrder": item.get("sortOrder"),
        }

    missing_links: List[Dict[str, str]] = []
    mismatches: List[Dict[str, Any]] = []
    missing_stages: List[str] = []
    stage_map_present = set(stage_data.keys())

    for stage_id in expected_by_stage:
        actual_stage = stage_data.get(stage_id)
        if not actual_stage:
            missing_stages.append(stage_id)
            continue

        actual_links = actual_stage.get("programStageDataElements", [])
        actual_by_code = {}
        for row in actual_links:
            de = row.get("dataElement", {}) or {}
            code = str(de.get("code", "")).strip()
            de_uid = de.get("id")
            if code:
                actual_by_code[code] = {
                    "id": de_uid,
                    "compulsory": bool(row.get("compulsory", False)),
                    "sortOrder": int(row.get("sortOrder", 0) or 0),
                }
            elif de_uid:
                # Fallback by DE UID when code is unavailable
                actual_by_code[de_uid] = {
                    "id": de_uid,
                    "compulsory": bool(row.get("compulsory", False)),
                    "sortOrder": int(row.get("sortOrder", 0) or 0),
                }

        for exp_code, exp_payload in expected_by_stage[stage_id].items():
            de_uid = exp_payload.get("dataElementUid")
            expected_key = exp_code if exp_code in actual_by_code else de_uid
            if not expected_key:
                missing_links.append(
                    {"programStageId": stage_id, "dataElementCode": exp_code, "reason": "no_de_uid_from_seed"}
                )
                continue

            actual_link = actual_by_code.get(expected_key)
            if not actual_link:
                missing_links.append(
                    {
                        "programStageId": stage_id,
                        "dataElementCode": exp_code,
                        "reason": "missing_from_stage",
                    }
                )
                continue

            link_mismatches: List[Dict[str, str]] = []
            if normalise_value(exp_payload.get("compulsory")) != normalise_value(actual_link.get("compulsory")):
                link_mismatches.append(
                    {
                        "field": "compulsory",
                        "expected": normalise_value(exp_payload.get("compulsory")),
                        "actual": normalise_value(actual_link.get("compulsory")),
                    }
                )
            if normalise_value(exp_payload.get("sortOrder")) != normalise_value(actual_link.get("sortOrder")):
                link_mismatches.append(
                    {
                        "field": "sortOrder",
                        "expected": normalise_value(exp_payload.get("sortOrder")),
                        "actual": normalise_value(actual_link.get("sortOrder")),
                    }
                )
            if link_mismatches:
                mismatches.append(
                    {
                        "programStageId": stage_id,
                        "dataElementCode": exp_code,
                        "dataElementUid": actual_link.get("id"),
                        "differences": link_mismatches,
                    }
                )

    extra_stages = [sid for sid in stage_data.keys() if sid not in expected_by_stage]
    return {
        "expectedLinkCount": len(links),
        "missingLinkCount": len(missing_links),
        "mismatchLinkCount": len(mismatches),
        "extraStageCount": len(extra_stages),
        "missingStageIds": sorted(set(missing_stages)),
        "missingLinks": missing_links,
        "mismatchedLinks": mismatches,
        "extraStageIds": sorted(extra_stages),
    }


def rank_matches(
    expected_item: Dict[str, Any],
    actual_items: Iterable[Dict[str, Any]],
    min_score: float = 0.45,
    max_results: int = 6,
) -> List[Dict[str, Any]]:
    exp_name = normalize_for_match(expected_item.get("name", ""))
    exp_short = normalize_for_match(expected_item.get("shortName", ""))
    exp_code = normalize_for_match(expected_item.get("code", ""))
    exp_name_stripped = normalize_pocus_name(exp_name)

    ranked: List[Dict[str, Any]] = []
    for actual in actual_items:
        act_id = normalise_value(actual.get("id"))
        if not act_id:
            continue
        act_name = normalize_for_match(actual.get("name", ""))
        act_short = normalize_for_match(actual.get("shortName", ""))
        act_code = normalize_for_match(actual.get("code", ""))
        act_name_stripped = normalize_pocus_name(act_name)

        score = 0.0
        reasons: List[str] = []

        if exp_code and act_code:
            if exp_code == act_code:
                score += 1.0
                reasons.append("code_exact")
            elif exp_code in act_code or act_code in exp_code:
                score += 0.65
                reasons.append("code_contains")

        if exp_name and act_name:
            score += 0.7 * SequenceMatcher(None, exp_name, act_name).ratio()
            if exp_name in act_name or act_name in exp_name:
                score += 0.1
                reasons.append("name_contains")
            if normalize_for_match(exp_name_stripped) and normalize_for_match(act_name_stripped):
                score += 0.1 * SequenceMatcher(None, exp_name_stripped, act_name_stripped).ratio()

        if exp_short and act_short:
            score += 0.2 * SequenceMatcher(None, exp_short, act_short).ratio()

        if score >= min_score:
            ranked.append(
                {
                    "id": act_id,
                    "name": actual.get("name", ""),
                    "shortName": actual.get("shortName", ""),
                    "code": actual.get("code", ""),
                    "score": round(min(1.0, score), 4),
                    "reasons": reasons,
                }
            )

    ranked.sort(key=lambda item: item["score"], reverse=True)
    return ranked[:max_results]


def build_broad_section(
    expected: Dict[str, Dict[str, Any]],
    actual: Dict[str, Dict[str, Any]],
    label: str,
    min_score: float = 0.45,
) -> Dict[str, Any]:
    actual_by_uid = {normalise_value(item.get("id")): item for item in actual.values() if normalise_value(item.get("id"))}
    missing_expected = [uid for uid in expected.keys() if uid not in actual_by_uid]
    high_confidence_matches = 0
    suggestion_payload = []

    for expected_id in sorted(missing_expected):
        exp_item = expected[expected_id]
        candidates = rank_matches(exp_item, actual.values(), min_score=min_score, max_results=8)
        if candidates and candidates[0]["score"] >= 0.75:
            high_confidence_matches += 1
        suggestion_payload.append(
            {
                "expectedId": expected_id,
                "expectedName": exp_item.get("name", ""),
                "expectedCode": exp_item.get("code", ""),
                "possibleMatches": candidates,
            }
        )

    return {
        "label": label,
        "expectedCount": len(expected),
        "presentByUid": len(expected) - len(missing_expected),
        "missingByUid": len(missing_expected),
        "highConfidenceMatchCount": high_confidence_matches,
        "matchesByExpectedId": suggestion_payload,
    }


def validate_expected_subset(expected_ids: List[str], endpoint_counts: Dict[str, int], expected_sets: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    seen = set()
    for collection in expected_sets.values():
        seen.update(collection.keys())
    expected_total = len(seen)
    extra_ids = [uid for uid in expected_ids if uid not in seen]
    return {
        "idsFileCount": len(expected_ids),
        "idsFileUnusedCount": len(extra_ids),
        "idsFileUnused": sorted(extra_ids),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="QA seed metadata against DHIS2")
    parser.add_argument("--no-broad-match", action="store_true", help="skip fuzzy name/code matching")
    parser.add_argument("--report", help="path to JSON report output")
    args = parser.parse_args()

    seed_dir = Path(env("QA_SEED_EXTRACT_DIR", env("QA_SEED_DIR", "/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml")))
    dhis2_url = env("QA_DHIS2_URL", env("DHIS2_URL"))
    dhis2_user = env("QA_DHIS2_USERNAME", env("DHIS2_USERNAME"))
    dhis2_pass = env("QA_DHIS2_PASSWORD", env("DHIS2_PASSWORD"))
    report_path = Path(
        args.report
        or env("QA_REPORT_PATH", "/Users/sean/Documents/GitHub/dhis2Sync/qa-seed-metadata-report.json")
    )
    batch_size = int(env("QA_BATCH_SIZE", "100") or 100)
    timeout = int(env("QA_REQUEST_TIMEOUT_SECONDS", "60") or 60)

    if not dhis2_url or not dhis2_user or not dhis2_pass:
        print("Missing QA_DHIS2_URL / QA_DHIS2_USERNAME / QA_DHIS2_PASSWORD")
        return 1

    if not seed_dir.exists():
        print(f"Seed folder not found: {seed_dir}")
        return 1

    expected = load_expected(seed_dir)

    # For this QA pass the destination/auth pair is intentionally the target where
    # seed metadata has been uploaded.
    client = ApiClient(dhis2_url, dhis2_user, dhis2_pass, timeout=timeout)

    try:
        actual_data_elements = client.fetch_by_ids(
            "dataElements",
            expected["dataElements"].keys(),
            "id,name,shortName,domainType,valueType,aggregationType,zeroIsSignificant,code,optionSet[id,code,name]",
            batch_size=batch_size,
        )
        actual_programs = client.fetch_by_ids(
            "programs",
            expected["programs"].keys(),
            "id,name,shortName,programType,trackedEntityType[id,name],displayFrontPageList,firstStageOffset,displayIncidentDate",
            batch_size=batch_size,
        )
        actual_program_stages = client.fetch_by_ids_with_nested(
            "programStages",
            expected["programStages"].keys(),
            "id,name,description,program[id,name],sortOrder,executionDateLabel,repeatable,generatedByEnrollmentDate,validationStrategy,displayGenerateEventBox,autoGenerateEvent,programStageDataElements[id,compulsory,sortOrder,dataElement[id,code,name]]",
        )
        actual_option_sets = client.fetch_by_ids(
            "optionSets",
            expected["optionSets"].keys(),
            "id,name,code,valueType,options[id,name,code]",
            batch_size=batch_size,
        )
        actual_datasets = client.fetch_by_ids(
            "dataSets",
            expected["dataSets"].keys(),
            "id,name,shortName,code,periodType,categoryCombo[id,name],expiryDays,openFuturePeriods",
            batch_size=batch_size,
        )
        actual_attributes = client.fetch_by_ids(
            "trackedEntityAttributes",
            expected["trackedEntityAttributes"].keys(),
            "id,name,shortName,formName,aggregationType,valueType,optionSet[id,code,name]",
            batch_size=batch_size,
        )
    except Exception as exc:
        print(f"Failed to fetch expected objects: {exc}")
        return 1

    results: Dict[str, Any] = {
        "summary": {
            "seedFolder": str(seed_dir),
            "dhis2Url": dhis2_url.rstrip("/"),
            "expected": {
                "dataElements": len(expected["dataElements"]),
                "programs": len(expected["programs"]),
                "programStages": len(expected["programStages"]),
                "trackedEntityAttributes": len(expected["trackedEntityAttributes"]),
                "optionSets": len(expected["optionSets"]),
                "dataSets": len(expected["dataSets"]),
                "programStageLinks": len(expected["programStageDataElements"]),
            },
            "actual": {
                "dataElements": len(actual_data_elements),
                "programs": len(actual_programs),
                "programStages": len(actual_program_stages),
                "trackedEntityAttributes": len(actual_attributes),
                "optionSets": len(actual_option_sets),
                "dataSets": len(actual_datasets),
            },
        },
        "checks": {},
    }

    results["checks"]["dataElements"] = validate_collection(
        "dataElements",
        expected["dataElements"],
        actual_data_elements,
        [
            ("name", "name"),
            ("shortName", "shortName"),
            ("domainType", "domainType"),
            ("valueType", "valueType"),
            ("aggregationType", "aggregationType"),
            ("zeroIsSignificant", "zeroIsSignificant"),
            ("code", "code"),
        ],
    )

    # optionSet code is nested on actual side; fix it after the general compare
    results["checks"]["dataElements"]["optionSetCodeDiffs"] = []
    for row in results["checks"]["dataElements"]["mismatches"]:
        exp_id = row["id"]
        act_row = actual_data_elements.get(exp_id, {})
        exp_set_code = expected["dataElements"][exp_id].get("optionSetCode", "")
        act_set = act_row.get("optionSet", {})
        act_set_code = act_set.get("code", "")
        if normalise_value(exp_set_code) != normalise_value(act_set_code):
            row["differences"].append(
                {
                    "field": "optionSetCode",
                    "expected": normalise_value(exp_set_code),
                    "actual": normalise_value(act_set_code),
                }
            )
            if row not in results["checks"]["dataElements"]["optionSetCodeDiffs"]:
                results["checks"]["dataElements"]["optionSetCodeDiffs"].append(row)

    results["checks"]["programs"] = validate_collection(
        "programs",
        expected["programs"],
        actual_programs,
        [
            ("name", "name"),
            ("shortName", "shortName"),
            ("programType", "programType"),
        ],
    )
    # program-level field normalization (DHIS2 names differ for some fields)
    for row in results["checks"]["programs"]["mismatches"]:
        exp = expected["programs"][row["id"]]
        act = actual_programs[row["id"]]
        # tracked entity type
        act_tea = ""
        if isinstance(act.get("trackedEntityType"), dict):
            act_tea = normalise_value(act["trackedEntityType"].get("id"))
        act_front_page = normalise_value(act.get("displayFrontPageList"))
        exp_front_page = normalise_value(exp.get("displayFrontPageList"))
        if act_front_page != exp_front_page:
            row["differences"].append(
                {
                    "field": "displayFrontPageList",
                    "expected": exp_front_page,
                    "actual": act_front_page,
                }
            )
        if normalise_value(exp.get("trackedEntityType")) != act_tea:
            row["differences"].append(
                {
                    "field": "trackedEntityType",
                    "expected": normalise_value(exp.get("trackedEntityType")),
                    "actual": act_tea,
                }
            )

    results["checks"]["programStages"] = validate_collection(
        "programStages",
        expected["programStages"],
        actual_program_stages,
        [
            ("name", "name"),
            ("description", "description"),
            ("sortOrder", "sortOrder"),
            ("executionDateLabel", "executionDateLabel"),
            ("repeatable", "repeatable"),
            ("generatedByEnrollmentDate", "generatedByEnrollmentDate"),
            ("validationStrategy", "validationStrategy"),
            ("displayGenerateEventBox", "displayGenerateEventBox"),
            ("autoGenerateEvent", "autoGenerateEvent"),
        ],
    )
    for row in results["checks"]["programStages"]["mismatches"]:
        exp = expected["programStages"][row["id"]]
        act = actual_program_stages[row["id"]]
        exp_prog = normalise_value(exp.get("programId"))
        act_prog = normalise_value((act.get("program") or {}).get("id", ""))
        if exp_prog != act_prog:
            row["differences"].append(
                {
                    "field": "programId",
                    "expected": exp_prog,
                    "actual": act_prog,
                }
            )

    results["checks"]["trackedEntityAttributes"] = validate_collection(
        "trackedEntityAttributes",
        expected["trackedEntityAttributes"],
        actual_attributes,
        [
            ("name", "name"),
            ("shortName", "shortName"),
            ("formName", "formName"),
            ("aggregationType", "aggregationType"),
            ("valueType", "valueType"),
        ],
    )
    # option set on tracked entity attrs is nested
    for row in results["checks"]["trackedEntityAttributes"]["mismatches"]:
        exp_row = expected["trackedEntityAttributes"][row["id"]]
        act_row = actual_attributes[row["id"]]
        exp_opt_code = normalise_value(exp_row.get("optionSetCode"))
        act_opt_code = normalise_value((act_row.get("optionSet") or {}).get("code", ""))
        if exp_opt_code != act_opt_code:
            row["differences"].append(
                {
                    "field": "optionSetCode",
                    "expected": exp_opt_code,
                    "actual": act_opt_code,
                }
            )

    results["checks"]["optionSets"] = compare_option_sets(expected["optionSets"], actual_option_sets)
    results["checks"]["dataSets"] = validate_collection(
        "dataSets",
        expected["dataSets"],
        actual_datasets,
        [
            ("name", "name"),
            ("shortName", "shortName"),
            ("code", "code"),
            ("periodType", "periodType"),
            ("expiryDays", "expiryDays"),
            ("openFuturePeriods", "openFuturePeriods"),
        ],
    )
    # categoryCombo comparison for datasets is name-based for the extracted CSV default value
    for row in results["checks"]["dataSets"]["mismatches"]:
        exp = expected["dataSets"][row["id"]]
        act = actual_datasets[row["id"]]
        exp_combo = normalise_value(exp.get("categoryCombo"))
        act_combo = normalise_value((act.get("categoryCombo") or {}).get("name", "")) or normalise_value(
            (act.get("categoryCombo") or {}).get("id", "")
        )
        if exp_combo != act_combo:
            row["differences"].append(
                {
                    "field": "categoryCombo",
                    "expected": exp_combo,
                    "actual": act_combo,
                }
            )

    results["checks"]["programStageDataElements"] = compare_program_stage_data_elements(
        expected["programStageDataElements"],
        actual_program_stages,
        expected["deCodeToUid"],
    )
    results["checks"]["idsFile"] = validate_expected_subset(
        expected.get("ids", []),
        results["summary"]["expected"],
        {
            "dataElements": expected["dataElements"],
            "programs": expected["programs"],
            "programStages": expected["programStages"],
            "trackedEntityAttributes": expected["trackedEntityAttributes"],
            "dataSets": expected["dataSets"],
            "optionSets": expected["optionSets"],
        },
    )

    if not args.no_broad_match:
        broad_summary: Dict[str, Any] = {}
        try:
            broad_summary["programs"] = build_broad_section(
                expected["programs"],
                {row["id"]: row for row in client.fetch_all("programs", "id,name,shortName,code")},
                "programs",
            )
            broad_summary["programStages"] = build_broad_section(
                expected["programStages"],
                {row["id"]: row for row in client.fetch_all("programStages", "id,name,shortName,code,program[id,name]")},
                "programStages",
            )
            broad_summary["dataElements"] = build_broad_section(
                expected["dataElements"],
                {row["id"]: row for row in client.fetch_all("dataElements", "id,name,shortName,code")},
                "dataElements",
            )
            broad_summary["trackedEntityAttributes"] = build_broad_section(
                expected["trackedEntityAttributes"],
                {row["id"]: row for row in client.fetch_all("trackedEntityAttributes", "id,name,shortName,code,formName")},
                "trackedEntityAttributes",
            )
            broad_summary["optionSets"] = build_broad_section(
                expected["optionSets"],
                {row["id"]: row for row in client.fetch_all("optionSets", "id,name,shortName,code")},
                "optionSets",
            )
            broad_summary["dataSets"] = build_broad_section(
                expected["dataSets"],
                {row["id"]: row for row in client.fetch_all("dataSets", "id,name,shortName,code")},
                "dataSets",
            )
            results["checks"]["broadMatch"] = broad_summary
        except Exception as exc:
            results["checks"]["broadMatchError"] = {
                "message": str(exc)
            }

    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"QA report written to: {report_path}")
    print(
        "\n".join(
            [
                f"Data elements: {results['checks']['dataElements']['presentCount']} present / {results['checks']['dataElements']['missingCount']} missing",
                f"Programs: {results['checks']['programs']['presentCount']} present / {results['checks']['programs']['missingCount']} missing",
                f"Program stages: {results['checks']['programStages']['presentCount']} present / {results['checks']['programStages']['missingCount']} missing",
                f"Option sets: {results['checks']['optionSets']['presentCount']} present / {results['checks']['optionSets']['missingCount']} missing",
                f"Data sets: {results['checks']['dataSets']['presentCount']} present / {results['checks']['dataSets']['missingCount']} missing",
                f"Program-stage-DE links checked: {results['checks']['programStageDataElements']['expectedLinkCount']} (missing links: {results['checks']['programStageDataElements']['missingLinkCount']}, mismatches: {results['checks']['programStageDataElements']['mismatchLinkCount']})",
            ]
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
