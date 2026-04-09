#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


OUTPUT_DIR = Path("docs/seed-extracted/POCUS workbook_xlsx_xml")
SOURCE_PROGRAM_ID = "Ks8KD6s1E2M"
SOURCE_STAGE_ID = "VnJpYVszysY"

TARGET_PROGRAM_NAME = "POC - Ultrasound Patient Tracker"
TARGET_TET_NAME = "POC - Ultrasound Patient"
TARGET_STAGE_NAME = "Ultrasound Scan Visit"

TEA_SPECS = [
    {
        "key": "patient_name",
        "name": "POC - US Patient - Name",
        "reuseExistingName": "POCUS - Name",
        "shortName": "US patient name",
        "formName": "Patient name",
        "valueType": "TEXT",
        "displayInList": True,
        "searchable": True,
        "mandatory": True,
        "unique": False,
    },
    {
        "key": "gravida",
        "name": "POC - US Patient - Gravida",
        "shortName": "US gravida",
        "formName": "Gravida",
        "valueType": "INTEGER_ZERO_OR_POSITIVE",
        "displayInList": True,
        "searchable": True,
        "mandatory": False,
        "unique": False,
    },
    {
        "key": "parity",
        "name": "POC - US Patient - Parity",
        "shortName": "US parity",
        "formName": "Parity",
        "valueType": "INTEGER_ZERO_OR_POSITIVE",
        "displayInList": True,
        "searchable": True,
        "mandatory": False,
        "unique": False,
    },
    {
        "key": "address",
        "name": "POC - US Patient - Address",
        "shortName": "US address",
        "formName": "Address",
        "valueType": "TEXT",
        "displayInList": True,
        "searchable": True,
        "mandatory": False,
        "unique": False,
    },
    {
        "key": "age",
        "name": "POC - US Patient - Age",
        "reuseExistingName": "POCUS - Age",
        "shortName": "US age",
        "formName": "Age",
        "valueType": "INTEGER_ZERO_OR_POSITIVE",
        "displayInList": False,
        "searchable": False,
        "mandatory": False,
        "unique": False,
    },
    {
        "key": "composite_key",
        "name": "POC - US Patient - Composite key",
        "shortName": "US composite key",
        "formName": "Composite key",
        "valueType": "TEXT",
        "displayInList": False,
        "searchable": True,
        "mandatory": False,
        "unique": False,
    },
]

PATIENT_IDENTITY_DE_IDS = {
    "ehiaUX7CdEW",  # Name of patient
    "U7az32tvPfm",  # Gravida
    "C4uSCKQOcR4",  # Parity
    "hdngAAEJnHS",  # Address
    "ivDd2DvdAOL",  # Age
}


@dataclass
class Api:
    base_url: str
    auth_header: dict[str, str]
    timeout: int = 120

    @staticmethod
    def from_config(path: str) -> "Api":
        cfg = json.loads(Path(path).read_text(encoding="utf-8"))
        base = os.getenv("QA_DHIS2_URL", cfg.get("base_url", "")).strip().rstrip("/")
        if base.endswith("/api"):
            base = base[:-4]
        username = os.getenv("QA_DHIS2_USERNAME", cfg.get("username", "")).strip()
        password = os.getenv("QA_DHIS2_PASSWORD", cfg.get("password", "")).strip()
        if not base or not username or not password:
            raise SystemExit("Missing DHIS2 credentials")
        token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        return Api(base, {"Authorization": f"Basic {token}", "Accept": "application/json"})

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> tuple[int, Any]:
        url = f"{self.base_url}/api/{path.lstrip('/')}"
        headers = dict(self.auth_header)
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, method=method.upper(), headers=headers, data=data)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                status = getattr(resp, "status", 200)
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            status = exc.code
        try:
            parsed: Any = json.loads(raw)
        except Exception:
            parsed = {"raw": raw[:4000]}
        return status, parsed

    def get(self, path: str) -> tuple[int, Any]:
        return self.request("GET", path)

    def post(self, path: str, payload: dict[str, Any]) -> tuple[int, Any]:
        return self.request("POST", path, payload)


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def normalize(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def generated_ids(api: Api, count: int) -> list[str]:
    status, payload = api.get(f"system/id.json?limit={count}")
    if status != 200:
        raise SystemExit(f"Failed to generate ids: HTTP {status}")
    codes = payload.get("codes") or []
    if len(codes) != count:
        raise SystemExit(f"Expected {count} generated ids, got {len(codes)}")
    return list(codes)


def first_by_name(rows: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    for row in rows:
        if normalize(row.get("name")) == name:
            return row
    return None


def fetch_source_program(api: Api) -> dict[str, Any]:
    fields = (
        "id,name,programType,organisationUnits[id,name],programStages[id,name,repeatable,"
        "programStageSections[id,name,sortOrder],programStageDataElements[id,sortOrder,compulsory,"
        "dataElement[id,name,shortName,formName,code,description,valueType,domainType,"
        "aggregationType,zeroIsSignificant,optionSet[id,name],categoryCombo[id,name]]]]"
    )
    status, payload = api.get(
        f"programs/{SOURCE_PROGRAM_ID}.json?fields={urllib.parse.quote(fields, safe='[],=')}"
    )
    if status != 200 or not isinstance(payload, dict):
        raise SystemExit(f"Failed to load source ultrasound program: HTTP {status}")
    return payload


def fetch_existing_targets(api: Api) -> dict[str, Any]:
    existing: dict[str, Any] = {}
    status, payload = api.get(
        "programs.json?paging=false&fields=id,name,shortName,programType&filter=name:eq:"
        + urllib.parse.quote(TARGET_PROGRAM_NAME)
    )
    if status == 200 and isinstance(payload, dict):
        existing["program"] = payload.get("programs") or []
    else:
        existing["program"] = []

    status, payload = api.get(
        "trackedEntityTypes.json?paging=false&fields=id,name,shortName&filter=name:eq:"
        + urllib.parse.quote(TARGET_TET_NAME)
    )
    if status == 200 and isinstance(payload, dict):
        existing["tet"] = payload.get("trackedEntityTypes") or []
    else:
        existing["tet"] = []

    tea_rows: list[dict[str, Any]] = []
    for spec in TEA_SPECS:
        for tea_name in {spec["name"], spec.get("reuseExistingName", "")} - {""}:
            status, payload = api.get(
                "trackedEntityAttributes.json?paging=false&fields=id,name,shortName,formName,valueType&filter=name:eq:"
                + urllib.parse.quote(tea_name)
            )
            if status == 200 and isinstance(payload, dict):
                tea_rows.extend(payload.get("trackedEntityAttributes") or [])
    existing["teas"] = tea_rows
    return existing


def split_stage_elements(source_stage: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    identity_rows: list[dict[str, Any]] = []
    scan_rows: list[dict[str, Any]] = []
    for row in source_stage.get("programStageDataElements") or []:
        de = row.get("dataElement") or {}
        de_id = normalize(de.get("id"))
        if de_id in PATIENT_IDENTITY_DE_IDS:
            identity_rows.append(row)
        else:
            scan_rows.append(row)
    return identity_rows, scan_rows


def allocate_ids(api: Api, section_count: int) -> dict[str, Any]:
    new_tea_specs = [spec for spec in TEA_SPECS if not spec.get("reuseExistingName")]
    needed = 1 + len(new_tea_specs) + len(TEA_SPECS) + len(TEA_SPECS) + 1 + 1 + section_count
    codes = generated_ids(api, needed)
    idx = 0

    def take() -> str:
        nonlocal idx
        code = codes[idx]
        idx += 1
        return code

    return {
        "tet": take(),
        "teas": {spec["key"]: (None if spec.get("reuseExistingName") else take()) for spec in TEA_SPECS},
        "tetas": {spec["key"]: take() for spec in TEA_SPECS},
        "pteas": {spec["key"]: take() for spec in TEA_SPECS},
        "program": take(),
        "stage": take(),
        "sections": [take() for _ in range(section_count)],
    }


def build_payload(
    source_program: dict[str, Any],
    ids: dict[str, Any],
    existing_tea_by_name: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any]]:
    source_stage = (source_program.get("programStages") or [None])[0]
    if not source_stage:
        raise SystemExit("Source ultrasound program has no stage")

    identity_rows, scan_rows = split_stage_elements(source_stage)
    section_names = [
        normalize(section.get("name"))
        for section in source_stage.get("programStageSections") or []
        if normalize(section.get("name")) != "Patient Demographics"
    ]

    teas = []
    tetas = []
    pteas = []
    reused_teas = []
    created_teas = []
    for spec in TEA_SPECS:
        if spec.get("reuseExistingName"):
            existing = existing_tea_by_name.get(spec["reuseExistingName"])
            if not existing:
                raise SystemExit(f"Expected reusable TEA not found: {spec['reuseExistingName']}")
            tea_id = existing["id"]
            reused_teas.append(
                {
                    "key": spec["key"],
                    "existingName": existing["name"],
                    "existingId": existing["id"],
                }
            )
        else:
            tea_id = ids["teas"][spec["key"]]
            teas.append(
                {
                    "id": tea_id,
                    "name": spec["name"],
                    "shortName": spec["shortName"],
                    "formName": spec["formName"],
                    "valueType": spec["valueType"],
                    "aggregationType": "NONE",
                    "unique": spec["unique"],
                    "confidential": False,
                    "publicAccess": "--------",
                    "externalAccess": False,
                    "userGroupAccesses": [],
                    "userAccesses": [],
                }
            )
            created_teas.append({"key": spec["key"], "name": spec["name"], "id": tea_id})
        tetas.append(
            {
                "id": ids["tetas"][spec["key"]],
                "trackedEntityType": {"id": ids["tet"]},
                "trackedEntityAttribute": {"id": tea_id},
                "mandatory": spec["mandatory"],
                "searchable": spec["searchable"],
            }
        )
        pteas.append(
            {
                "id": ids["pteas"][spec["key"]],
                "program": {"id": ids["program"]},
                "trackedEntityAttribute": {"id": tea_id},
                "mandatory": spec["mandatory"],
                "searchable": spec["searchable"],
                "displayInList": spec["displayInList"],
            }
        )

    section_map = {name: ids["sections"][i] for i, name in enumerate(section_names)}
    program_stage_sections = []
    for index, section in enumerate(source_stage.get("programStageSections") or []):
        section_name = normalize(section.get("name"))
        if section_name == "Patient Demographics":
            continue
        section_id = section_map[section_name]
        section_elements = []
        for row in scan_rows:
            de = row.get("dataElement") or {}
            de_name = normalize(de.get("name"))
            form_name = normalize(de.get("formName"))
            if section_name == "Scanner Details" and de_name in {
                "POC - US - Name of Scanner",
                "POC - US - Designation",
            }:
                section_elements.append({"id": de["id"]})
            elif section_name == "Pregnancy details" and de_name == "POC - US Gestational age":
                section_elements.append({"id": de["id"]})
            elif section_name == "Scan Details" and de_name in {
                "POC - US - Location scan performed",
                "POC - US - Reason scan performed",
                "POC - US - All ultrasound findings NORMAL",
            }:
                section_elements.append({"id": de["id"]})
            elif section_name == "Complications Found on Ultrasound" and (
                de_name.startswith("POC - US Complications found on ultrasound")
                or de_name == "POC - US New Finding?"
            ):
                section_elements.append({"id": de["id"]})
            elif section_name == "Management of complications identified" and de_name.startswith(
                "POC - US Management of complications identified"
            ):
                section_elements.append({"id": de["id"]})
            elif section_name == "Other information" and de_name == "POC - US First scan in pregnancy":
                section_elements.append({"id": de["id"]})
            elif section_name == "Comments" and form_name == "Comments":
                section_elements.append({"id": de["id"]})
        program_stage_sections.append(
            {
                "id": section_id,
                "name": section_name,
                "sortOrder": section.get("sortOrder"),
                "programStage": {"id": ids["stage"]},
                "dataElements": section_elements,
            }
        )

    psdes = []
    for order, row in enumerate(scan_rows, start=1):
        de = row.get("dataElement") or {}
        psdes.append(
            {
                "programStage": {"id": ids["stage"]},
                "dataElement": {"id": de["id"]},
                "sortOrder": order,
                "compulsory": False,
                "allowProvidedElsewhere": False,
                "displayInReports": False,
                "renderOptionsAsRadio": False,
                "skipSynchronization": False,
            }
        )

    payload = {
        "trackedEntityTypes": [
            {
                "id": ids["tet"],
                "name": TARGET_TET_NAME,
                "shortName": "US Patient",
                "sharing": {"public": "--------", "external": False, "users": {}, "userGroups": {}},
                "publicAccess": "--------",
                "externalAccess": False,
                "userGroupAccesses": [],
                "userAccesses": [],
            }
        ],
        "trackedEntityAttributes": teas,
        "trackedEntityTypeAttributes": tetas,
        "programs": [
            {
                "id": ids["program"],
                "name": TARGET_PROGRAM_NAME,
                "shortName": "US Patient Tracker",
                "programType": "WITH_REGISTRATION",
                "trackedEntityType": {"id": ids["tet"]},
                "displayIncidentDate": True,
                "displayEnrollmentDate": True,
                "onlyEnrollOnce": False,
                "selectEnrollmentDatesInFuture": False,
                "selectIncidentDatesInFuture": False,
                "skipOffline": False,
                "useFirstStageDuringRegistration": False,
                "captureCoordinates": False,
                "orgUnitLabel": "Facility",
                "enrollmentLabel": "Patient registration",
                "programStageLabel": "Scan visit",
                "completeEventsExpiryDays": 0,
                "expiryDays": 0,
                "organisationUnits": source_program.get("organisationUnits") or [],
                "publicAccess": "--------",
                "externalAccess": False,
                "userGroupAccesses": [],
                "userAccesses": [],
            }
        ],
        "programTrackedEntityAttributes": pteas,
        "programStages": [
            {
                "id": ids["stage"],
                "name": TARGET_STAGE_NAME,
                "shortName": "US Scan Visit",
                "program": {"id": ids["program"]},
                "repeatable": True,
                "generatedByEnrollmentDate": False,
                "allowGenerateNextVisit": False,
                "openAfterEnrollment": False,
                "remindCompleted": False,
                "standardInterval": 0,
                "displayGenerateEventBox": False,
                "captureCoordinates": False,
                "blockEntryForm": False,
                "executionDateLabel": "Scan date",
                "publicAccess": "--------",
                "externalAccess": False,
                "userGroupAccesses": [],
                "userAccesses": [],
            }
        ],
        "programStageSections": program_stage_sections,
        "programStageDataElements": psdes,
    }

    plan = {
        "sourceProgram": {
            "id": source_program["id"],
            "name": source_program["name"],
            "stageId": source_stage["id"],
            "stageName": source_stage["name"],
            "orgUnits": source_program.get("organisationUnits") or [],
        },
        "targetProgram": {
            "name": TARGET_PROGRAM_NAME,
            "type": "WITH_REGISTRATION",
            "trackedEntityType": TARGET_TET_NAME,
            "repeatableStage": TARGET_STAGE_NAME,
        },
        "searchableTeas": [spec["name"] for spec in TEA_SPECS if spec["searchable"]],
        "reusedTrackedEntityAttributes": reused_teas,
        "createdTrackedEntityAttributes": created_teas,
        "identityDataElementsMovedToTeas": [
            {
                "id": (row.get("dataElement") or {}).get("id"),
                "name": (row.get("dataElement") or {}).get("name"),
                "formName": (row.get("dataElement") or {}).get("formName"),
            }
            for row in identity_rows
        ],
        "scanStageDataElementsRetained": [
            {
                "id": (row.get("dataElement") or {}).get("id"),
                "name": (row.get("dataElement") or {}).get("name"),
                "formName": (row.get("dataElement") or {}).get("formName"),
            }
            for row in scan_rows
        ],
        "programStageSections": [
            {"name": section.get("name"), "sortOrder": section.get("sortOrder")}
            for section in source_stage.get("programStageSections") or []
            if normalize(section.get("name")) != "Patient Demographics"
        ],
    }
    return payload, plan


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build a separate ultrasound tracker metadata package from the live event-program model."
    )
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    api = Api.from_config(args.config)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = utc_stamp()

    source_program = fetch_source_program(api)
    existing = fetch_existing_targets(api)
    existing_summary = {
        "program": existing.get("program") or [],
        "trackedEntityType": existing.get("tet") or [],
        "trackedEntityAttributes": existing.get("teas") or [],
    }
    backup_path = OUTPUT_DIR / f"ultrasound_tracker_build_existing_state_{stamp}.json"
    write_json(backup_path, existing_summary)

    blocking_existing_teas = [
        row
        for row in existing_summary["trackedEntityAttributes"]
        if normalize(row.get("name")) not in {spec.get("reuseExistingName", "") for spec in TEA_SPECS}
    ]
    if existing_summary["program"] or existing_summary["trackedEntityType"] or blocking_existing_teas:
        raise SystemExit(
            "Target ultrasound tracker objects already exist by name. Review "
            f"{backup_path} before attempting create flow."
        )

    section_count = len(
        [
            section
            for section in (source_program.get("programStages", [])[0].get("programStageSections") or [])
            if normalize(section.get("name")) != "Patient Demographics"
        ]
    )
    ids = allocate_ids(api, section_count)
    existing_tea_by_name = {
        normalize(row.get("name")): row for row in existing_summary["trackedEntityAttributes"]
    }
    payload, plan = build_payload(source_program, ids, existing_tea_by_name)

    plan_path = OUTPUT_DIR / f"ultrasound_tracker_build_plan_{stamp}.json"
    payload_path = OUTPUT_DIR / f"ultrasound_tracker_build_payload_{stamp}.json"
    write_json(plan_path, {"backup": str(backup_path), "ids": ids, "plan": plan})
    write_json(payload_path, payload)
    print(f"Wrote plan: {plan_path}")
    print(f"Wrote payload: {payload_path}")

    if not args.apply:
        return 0

    dry_status, dry_report = api.post(
        "metadata?importStrategy=CREATE&atomicMode=ALL&dryRun=true",
        payload,
    )
    dry_path = OUTPUT_DIR / f"ultrasound_tracker_build_dryrun_{stamp}.json"
    write_json(dry_path, {"http": dry_status, "response": dry_report, "payloadPath": str(payload_path)})
    print(f"Wrote dry-run report: {dry_path}")
    if dry_status != 200:
        raise SystemExit(f"Dry-run failed: HTTP {dry_status}")

    apply_status, apply_report = api.post(
        "metadata?importStrategy=CREATE&atomicMode=ALL&dryRun=false",
        payload,
    )
    apply_path = OUTPUT_DIR / f"ultrasound_tracker_build_apply_{stamp}.json"
    write_json(apply_path, {"http": apply_status, "response": apply_report, "payloadPath": str(payload_path)})
    print(f"Wrote apply report: {apply_path}")
    if apply_status != 200:
        raise SystemExit(f"Apply failed: HTTP {apply_status}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
