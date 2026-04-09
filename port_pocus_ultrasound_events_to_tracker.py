#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


OUTPUT_DIR = Path("docs/seed-extracted/POCUS workbook_xlsx_xml")

SOURCE_PROGRAM_ID = "Ks8KD6s1E2M"
TARGET_PROGRAM_ID = "lJj7Mehwwdg"
TARGET_PROGRAM_STAGE_ID = "dx45RwFv7CA"
TARGET_TET_ID = "ixhzvloogMw"

SOURCE_IDENTITY_DES = {
    "ehiaUX7CdEW": "name",
    "U7az32tvPfm": "gravida",
    "C4uSCKQOcR4": "parity",
    "hdngAAEJnHS": "address",
    "ivDd2DvdAOL": "age",
}

TARGET_TEA_IDS = {
    "name": "RfWNHJjZirX",
    "gravida": "yscVMd9U54I",
    "parity": "pn4yS4cYlmf",
    "address": "B3xiIToPsRD",
    "age": "ulCIV0LTRgR",
    "composite_key": "z4V6bt4pWwO",
}

IDENTITY_FIELDS = ("name", "gravida", "parity", "address")


class Api:
    def __init__(self, base_url: str, username: str, password: str, timeout: int = 120):
        base = base_url.strip().rstrip("/")
        if base.endswith("/api"):
            base = base[:-4]
        token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        self.base_url = base
        self.headers = {"Authorization": f"Basic {token}", "Accept": "application/json"}
        self.timeout = timeout

    @classmethod
    def from_config(cls, path: str) -> "Api":
        cfg = json.loads(Path(path).read_text(encoding="utf-8"))
        base = os.getenv("QA_DHIS2_URL", cfg.get("base_url", "")).strip()
        user = os.getenv("QA_DHIS2_USERNAME", cfg.get("username", "")).strip()
        password = os.getenv("QA_DHIS2_PASSWORD", cfg.get("password", "")).strip()
        if not base or not user or not password:
            raise SystemExit("Missing DHIS2 credentials")
        return cls(base, user, password)

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> tuple[int, Any]:
        url = f"{self.base_url}/api/{path.lstrip('/')}"
        headers = dict(self.headers)
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, method=method.upper(), headers=headers, data=data)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                status = getattr(resp, "status", 200)
                raw = resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            status = exc.code
            raw = exc.read().decode("utf-8", errors="replace")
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


def normalize_text(value: Any) -> str:
    return " ".join(str(value or "").strip().lower().split())


def normalize_value(value: Any) -> str:
    return str(value or "").strip()


def composite_key(identity: dict[str, str]) -> str:
    return "|".join(
        [
            normalize_text(identity.get("name")),
            normalize_value(identity.get("gravida")),
            normalize_value(identity.get("parity")),
            normalize_text(identity.get("address")),
        ]
    )


def patient_key(identity: dict[str, str], org_unit: str) -> str:
    return composite_key(identity) + "|" + normalize_value(org_unit)


def generated_ids(api: Api, count: int) -> list[str]:
    status, payload = api.get(f"system/id.json?limit={count}")
    if status != 200:
        raise SystemExit(f"Failed to generate ids: HTTP {status}")
    codes = payload.get("codes") or []
    if len(codes) != count:
        raise SystemExit(f"Expected {count} generated ids, got {len(codes)}")
    return list(codes)


def fetch_source_events(api: Api) -> list[dict[str, Any]]:
    fields = "event,eventDate,occurredAt,status,orgUnit,dataValues[dataElement,value]"
    status, payload = api.get(
        "events.json?program="
        + SOURCE_PROGRAM_ID
        + "&skipPaging=true&fields="
        + urllib.parse.quote(fields, safe="[],=")
    )
    if status != 200:
        raise SystemExit(f"Failed to read source events: HTTP {status}")
    return payload.get("events") or []


def fetch_target_teis(api: Api) -> list[dict[str, Any]]:
    status, payload = api.get(
        "trackedEntityInstances.json?program="
        + TARGET_PROGRAM_ID
        + "&ouMode=ACCESSIBLE&paging=false"
    )
    if status != 200:
        raise SystemExit(f"Failed to read target TEIs: HTTP {status}")
    rows = payload.get("trackedEntityInstances") or []

    status, payload = api.get(
        "enrollments.json?program="
        + TARGET_PROGRAM_ID
        + "&ouMode=ACCESSIBLE&paging=false"
    )
    if status != 200:
        raise SystemExit(f"Failed to read target enrollments: HTTP {status}")
    enrollments = payload.get("enrollments") or []
    enrollments_by_tei: dict[str, list[dict[str, Any]]] = {}
    for enrollment in enrollments:
        tei_id = normalize_value(enrollment.get("trackedEntityInstance"))
        if tei_id:
            enrollments_by_tei.setdefault(tei_id, []).append(enrollment)

    for row in rows:
        tei_id = normalize_value(row.get("trackedEntityInstance"))
        row["enrollments"] = enrollments_by_tei.get(tei_id, [])
    return rows


def fetch_target_events(api: Api) -> list[dict[str, Any]]:
    fields = "event,eventDate,orgUnit,trackedEntityInstance,enrollment,status,dataValues[dataElement,value]"
    status, payload = api.get(
        "events.json?program="
        + TARGET_PROGRAM_ID
        + "&programStage="
        + TARGET_PROGRAM_STAGE_ID
        + "&skipPaging=true&fields="
        + urllib.parse.quote(fields, safe="[],=")
    )
    if status != 200:
        raise SystemExit(f"Failed to read target events: HTTP {status}")
    return payload.get("events") or []


def source_identity(event: dict[str, Any]) -> dict[str, str]:
    values = {dv.get("dataElement"): dv.get("value") for dv in event.get("dataValues") or []}
    return {field: normalize_value(values.get(de_id)) for de_id, field in SOURCE_IDENTITY_DES.items()}


def source_scan_payload(event: dict[str, Any]) -> list[dict[str, str]]:
    values = {dv.get("dataElement"): dv.get("value") for dv in event.get("dataValues") or []}
    rows = []
    for de_id, value in values.items():
        if de_id not in SOURCE_IDENTITY_DES and normalize_value(value) != "":
            rows.append({"dataElement": de_id, "value": normalize_value(value)})
    rows.sort(key=lambda row: row["dataElement"])
    return rows


def target_identity(tei: dict[str, Any]) -> dict[str, str]:
    values = {row.get("attribute"): row.get("value") for row in tei.get("attributes") or []}
    return {
        "name": normalize_value(values.get(TARGET_TEA_IDS["name"])),
        "gravida": normalize_value(values.get(TARGET_TEA_IDS["gravida"])),
        "parity": normalize_value(values.get(TARGET_TEA_IDS["parity"])),
        "address": normalize_value(values.get(TARGET_TEA_IDS["address"])),
        "age": normalize_value(values.get(TARGET_TEA_IDS["age"])),
        "composite_key": normalize_value(values.get(TARGET_TEA_IDS["composite_key"])),
    }


def event_signature(org_unit: str, event_date: str, data_values: list[dict[str, str]]) -> str:
    payload = [{"dataElement": row["dataElement"], "value": normalize_value(row["value"])} for row in data_values]
    payload.sort(key=lambda row: row["dataElement"])
    return json.dumps(
        {
            "orgUnit": normalize_value(org_unit),
            "eventDate": normalize_value(event_date),
            "dataValues": payload,
        },
        sort_keys=True,
        ensure_ascii=True,
    )


def existing_enrollment_id(tei: dict[str, Any]) -> str | None:
    enrollments = tei.get("enrollments") or []
    if not enrollments:
        return None
    return normalize_value(enrollments[0].get("enrollment")) or None


def build_plan(
    source_events: list[dict[str, Any]],
    target_teis: list[dict[str, Any]],
    target_events: list[dict[str, Any]],
    ids: list[str],
) -> dict[str, Any]:
    idx = 0
    tei_id_by_key: dict[str, str] = {}
    enrollment_id_by_key: dict[str, str] = {}
    existing_keys = {}
    for tei in target_teis:
        identity = target_identity(tei)
        key = patient_key(identity, normalize_value(tei.get("orgUnit")))
        tei_id = normalize_value(tei.get("trackedEntityInstance"))
        if key and tei_id:
            tei_id_by_key[key] = tei_id
            existing_keys[key] = tei
            enrollment_id = existing_enrollment_id(tei)
            if enrollment_id:
                enrollment_id_by_key[key] = enrollment_id

    existing_event_signatures: set[str] = set()
    for event in target_events:
        signature = event_signature(
            normalize_value(event.get("orgUnit")),
            normalize_value(event.get("eventDate")),
            [{"dataElement": row.get("dataElement"), "value": row.get("value")} for row in event.get("dataValues") or []],
        )
        existing_event_signatures.add(signature)

    patient_rows: dict[str, dict[str, Any]] = {}
    ordered_event_migrations: list[dict[str, Any]] = []
    for source_event in source_events:
        org_unit = normalize_value(source_event.get("orgUnit"))
        identity = source_identity(source_event)
        key = patient_key(identity, org_unit)
        if key not in patient_rows:
            tei_id = tei_id_by_key.get(key)
            enrollment_id = enrollment_id_by_key.get(key)
            create_tei = tei_id is None
            create_enrollment = enrollment_id is None
            if create_tei:
                tei_id = ids[idx]
                idx += 1
            if create_enrollment:
                enrollment_id = ids[idx]
                idx += 1
            patient_rows[key] = {
                "patientKey": key,
                "orgUnit": org_unit,
                "identity": identity,
                "compositeKey": composite_key(identity),
                "trackedEntityInstance": tei_id,
                "enrollment": enrollment_id,
                "createTei": create_tei,
                "createEnrollment": create_enrollment,
                "firstEventDate": normalize_value(source_event.get("eventDate") or source_event.get("occurredAt")),
                "sourceEvents": [],
            }

        row = patient_rows[key]
        row["sourceEvents"].append(source_event["event"])
        event_date = normalize_value(source_event.get("eventDate") or source_event.get("occurredAt"))
        data_values = source_scan_payload(source_event)
        signature = event_signature(org_unit, event_date, data_values)
        if signature in existing_event_signatures:
            event_id = None
            create_event = False
        else:
            event_id = ids[idx]
            idx += 1
            create_event = True
            existing_event_signatures.add(signature)

        ordered_event_migrations.append(
            {
                "sourceEvent": source_event["event"],
                "patientKey": key,
                "trackedEntityInstance": row["trackedEntityInstance"],
                "enrollment": row["enrollment"],
                "event": event_id,
                "eventDate": event_date,
                "orgUnit": org_unit,
                "status": normalize_value(source_event.get("status")) or "COMPLETED",
                "dataValues": data_values,
                "createEvent": create_event,
                "signature": signature,
            }
        )

    create_teis = [row for row in patient_rows.values() if row["createTei"]]
    create_enrollments = [row for row in patient_rows.values() if row["createEnrollment"]]
    create_events = [row for row in ordered_event_migrations if row["createEvent"]]

    return {
        "patients": list(patient_rows.values()),
        "events": ordered_event_migrations,
        "summary": {
            "sourceEvents": len(source_events),
            "sourceDistinctPatientKeys": len(patient_rows),
            "existingTeis": len(target_teis),
            "existingTrackerEvents": len(target_events),
            "createTeis": len(create_teis),
            "createEnrollments": len(create_enrollments),
            "createEvents": len(create_events),
            "generatedIdsAvailable": len(ids),
            "generatedIdsConsumed": idx,
        },
    }


def tei_payload(row: dict[str, Any]) -> dict[str, Any]:
    attrs = [
        {"attribute": TARGET_TEA_IDS["name"], "value": row["identity"]["name"]},
        {"attribute": TARGET_TEA_IDS["gravida"], "value": row["identity"]["gravida"]},
        {"attribute": TARGET_TEA_IDS["parity"], "value": row["identity"]["parity"]},
        {"attribute": TARGET_TEA_IDS["address"], "value": row["identity"]["address"]},
        {"attribute": TARGET_TEA_IDS["age"], "value": row["identity"]["age"]},
        {"attribute": TARGET_TEA_IDS["composite_key"], "value": row["compositeKey"]},
    ]
    return {
        "trackedEntityInstance": row["trackedEntityInstance"],
        "trackedEntityType": TARGET_TET_ID,
        "orgUnit": row["orgUnit"],
        "attributes": [attr for attr in attrs if normalize_value(attr["value"]) != ""],
    }


def enrollment_payload(row: dict[str, Any]) -> dict[str, Any]:
    event_date = row["firstEventDate"]
    return {
        "enrollment": row["enrollment"],
        "trackedEntityInstance": row["trackedEntityInstance"],
        "program": TARGET_PROGRAM_ID,
        "orgUnit": row["orgUnit"],
        "enrollmentDate": event_date,
        "incidentDate": event_date,
        "status": "ACTIVE",
    }


def tracker_event_payload(row: dict[str, Any]) -> dict[str, Any]:
    status = row["status"] if row["status"] in {"ACTIVE", "COMPLETED", "SCHEDULE", "SKIPPED"} else "COMPLETED"
    return {
        "event": row["event"],
        "program": TARGET_PROGRAM_ID,
        "programStage": TARGET_PROGRAM_STAGE_ID,
        "orgUnit": row["orgUnit"],
        "trackedEntityInstance": row["trackedEntityInstance"],
        "enrollment": row["enrollment"],
        "eventDate": row["eventDate"],
        "status": status,
        "dataValues": row["dataValues"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Port ultrasound events from the legacy event program into the new tracker program."
    )
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    api = Api.from_config(args.config)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = utc_stamp()

    source_events = fetch_source_events(api)
    target_teis = fetch_target_teis(api)
    target_events = fetch_target_events(api)

    backup = {
        "timestamp": stamp,
        "instanceUrl": api.base_url,
        "scope": {
            "sourceProgramId": SOURCE_PROGRAM_ID,
            "targetProgramId": TARGET_PROGRAM_ID,
            "targetProgramStageId": TARGET_PROGRAM_STAGE_ID,
            "targetTetId": TARGET_TET_ID,
        },
        "sourceEvents": source_events,
        "targetTeis": target_teis,
        "targetEvents": target_events,
    }
    backup_path = OUTPUT_DIR / f"ultrasound_tracker_port_backup_{stamp}.json"
    write_json(backup_path, backup)

    needed_ids = (
        len({patient_key(source_identity(ev), normalize_value(ev.get('orgUnit'))) for ev in source_events}) * 2
        + len(source_events)
    )
    ids = generated_ids(api, needed_ids)
    plan = build_plan(source_events, target_teis, target_events, ids)

    plan_path = OUTPUT_DIR / f"ultrasound_tracker_port_plan_{stamp}.json"
    write_json(plan_path, {"backupPath": str(backup_path), "plan": plan})

    if not args.apply:
        return 0

    tei_results = []
    enrollment_results = []
    event_results = []

    for row in plan["patients"]:
        if row["createTei"]:
            payload = tei_payload(row)
            status, response = api.post("trackedEntityInstances", payload)
            tei_results.append(
                {
                    "trackedEntityInstance": row["trackedEntityInstance"],
                    "patientKey": row["patientKey"],
                    "http": status,
                    "response": response,
                    "payload": payload,
                }
            )
            if status not in {200, 201}:
                raise SystemExit(f"TEI create failed for {row['trackedEntityInstance']}: HTTP {status}")

    for row in plan["patients"]:
        if row["createEnrollment"]:
            payload = enrollment_payload(row)
            status, response = api.post("enrollments", payload)
            enrollment_results.append(
                {
                    "enrollment": row["enrollment"],
                    "patientKey": row["patientKey"],
                    "http": status,
                    "response": response,
                    "payload": payload,
                }
            )
            if status not in {200, 201}:
                raise SystemExit(f"Enrollment create failed for {row['enrollment']}: HTTP {status}")

    for row in plan["events"]:
        if row["createEvent"]:
            payload = tracker_event_payload(row)
            status, response = api.post("events", payload)
            event_results.append(
                {
                    "event": row["event"],
                    "sourceEvent": row["sourceEvent"],
                    "patientKey": row["patientKey"],
                    "http": status,
                    "response": response,
                    "payload": payload,
                }
            )
            if status not in {200, 201}:
                raise SystemExit(f"Event create failed for {row['event']}: HTTP {status}")

    readback = {
        "targetTeis": fetch_target_teis(api),
        "targetEvents": fetch_target_events(api),
    }

    accountability = {
        "timestamp": stamp,
        "instanceUrl": api.base_url,
        "backupPath": str(backup_path),
        "planPath": str(plan_path),
        "summary": plan["summary"],
        "createResults": {
            "teis": tei_results,
            "enrollments": enrollment_results,
            "events": event_results,
        },
        "readbackSummary": {
            "teis": len(readback["targetTeis"]),
            "events": len(readback["targetEvents"]),
        },
        "sourceToTargetMap": [
            {
                "sourceEvent": row["sourceEvent"],
                "patientKey": row["patientKey"],
                "trackedEntityInstance": row["trackedEntityInstance"],
                "enrollment": row["enrollment"],
                "event": row["event"],
                "createEvent": row["createEvent"],
            }
            for row in plan["events"]
        ],
    }
    apply_path = OUTPUT_DIR / f"ultrasound_tracker_port_apply_{stamp}.json"
    write_json(apply_path, accountability)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
