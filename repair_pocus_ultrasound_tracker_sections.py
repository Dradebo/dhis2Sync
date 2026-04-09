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
SOURCE_STAGE_ID = "VnJpYVszysY"
TARGET_PROGRAM_ID = "lJj7Mehwwdg"
TARGET_STAGE_ID = "dx45RwFv7CA"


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

    def delete(self, path: str) -> tuple[int, Any]:
        return self.request("DELETE", path)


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


def fetch_stage(api: Api, stage_id: str) -> dict[str, Any]:
    fields = (
        "id,name,lastUpdated,sharing,publicAccess,externalAccess,userGroupAccesses[id,access],"
        "userAccesses[id,access],programStageSections[id,name,sortOrder,"
        "dataElements[id,name,formName],programStage[id,name]],"
        "programStageDataElements[dataElement[id,name,formName],sortOrder]"
    )
    status, payload = api.get(
        f"programStages/{stage_id}.json?fields={urllib.parse.quote(fields, safe='[],=')}"
    )
    if status != 200 or not isinstance(payload, dict):
        raise SystemExit(f"Failed to load stage {stage_id}: HTTP {status}")
    return payload


def fetch_program(api: Api, program_id: str) -> dict[str, Any]:
    fields = (
        "id,name,lastUpdated,sharing,publicAccess,externalAccess,userGroupAccesses[id,access],"
        "userAccesses[id,access],programStages[id,name],programTrackedEntityAttributes[id]"
    )
    status, payload = api.get(
        f"programs/{program_id}.json?fields={urllib.parse.quote(fields, safe='[],=')}"
    )
    if status != 200 or not isinstance(payload, dict):
        raise SystemExit(f"Failed to load program {program_id}: HTTP {status}")
    return payload


def fetch_stage_sections(api: Api, stage_id: str) -> list[dict[str, Any]]:
    fields = "id,name,sortOrder,programStage[id,name],dataElements[id,name,formName]"
    path = (
        "programStageSections.json?paging=false&fields="
        + urllib.parse.quote(fields, safe='[],=')
        + "&filter=programStage.id:eq:"
        + stage_id
    )
    status, payload = api.get(path)
    if status != 200 or not isinstance(payload, dict):
        raise SystemExit(f"Failed to load stage sections for {stage_id}: HTTP {status}")
    return payload.get("programStageSections") or []


def build_section_payload(source_stage: dict[str, Any], target_stage_id: str, ids: list[str]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    scan_rows = source_stage.get("programStageDataElements") or []
    source_sections = source_stage.get("programStageSections") or []
    sections = [s for s in source_sections if normalize(s.get("name")) != "Patient Demographics"]
    id_map = {normalize(section.get("name")): ids[i] for i, section in enumerate(sections)}

    planned_sections: list[dict[str, Any]] = []
    for section in sections:
        section_name = normalize(section.get("name"))
        members: list[dict[str, str]] = []
        for row in scan_rows:
            de = row.get("dataElement") or {}
            de_name = normalize(de.get("name"))
            form_name = normalize(de.get("formName"))
            if section_name == "Scanner Details" and de_name in {
                "POC - US - Name of Scanner",
                "POC - US - Designation",
            }:
                members.append({"id": de["id"]})
            elif section_name == "Pregnancy details" and de_name == "POC - US Gestational age":
                members.append({"id": de["id"]})
            elif section_name == "Scan Details" and de_name in {
                "POC - US - Location scan performed",
                "POC - US - Reason scan performed",
                "POC - US - All ultrasound findings NORMAL",
            }:
                members.append({"id": de["id"]})
            elif section_name == "Complications Found on Ultrasound" and (
                de_name.startswith("POC - US Complications found on ultrasound")
                or de_name == "POC - US New Finding?"
            ):
                members.append({"id": de["id"]})
            elif section_name == "Management of complications identified" and de_name.startswith(
                "POC - US Management of complications identified"
            ):
                members.append({"id": de["id"]})
            elif section_name == "Other information" and de_name == "POC - US First scan in pregnancy":
                members.append({"id": de["id"]})
            elif section_name == "Comments" and form_name == "Comments":
                members.append({"id": de["id"]})

        planned_sections.append(
            {
                "id": id_map[section_name],
                "name": section_name,
                "sortOrder": section.get("sortOrder"),
                "programStage": {"id": target_stage_id},
                "dataElements": members,
            }
        )

    return {"programStageSections": planned_sections}, planned_sections


def verify(api: Api) -> dict[str, Any]:
    target_stage = fetch_stage(api, TARGET_STAGE_ID)
    target_stage_sections = fetch_stage_sections(api, TARGET_STAGE_ID)
    source_stage = fetch_stage(api, SOURCE_STAGE_ID)
    source_stage_sections = fetch_stage_sections(api, SOURCE_STAGE_ID)
    return {
        "sourceStageSections": source_stage.get("programStageSections") or [],
        "sourceStageSectionsViaCollection": source_stage_sections,
        "targetStageSections": target_stage.get("programStageSections") or [],
        "targetStageSectionsViaCollection": target_stage_sections,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Repair the new POCUS ultrasound tracker section grouping using the live event-stage layout as guide."
    )
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    api = Api.from_config(args.config)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = utc_stamp()

    source_stage = fetch_stage(api, SOURCE_STAGE_ID)
    target_stage = fetch_stage(api, TARGET_STAGE_ID)
    target_program = fetch_program(api, TARGET_PROGRAM_ID)
    existing_target_sections = fetch_stage_sections(api, TARGET_STAGE_ID)
    ids = generated_ids(
        api,
        len([s for s in (source_stage.get("programStageSections") or []) if normalize(s.get("name")) != "Patient Demographics"]),
    )
    payload, plan = build_section_payload(source_stage, TARGET_STAGE_ID, ids)
    intended_names = [section["name"] for section in plan]
    existing_names = [normalize(section.get("name")) for section in existing_target_sections]

    backup = {
        "timestamp": stamp,
        "instanceUrl": api.base_url,
        "scope": {
            "sourceStageId": SOURCE_STAGE_ID,
            "targetProgramId": TARGET_PROGRAM_ID,
            "targetStageId": TARGET_STAGE_ID,
        },
        "sourceStage": source_stage,
        "targetProgram": target_program,
        "targetStage": target_stage,
        "targetStageSections": existing_target_sections,
    }
    backup_path = OUTPUT_DIR / f"ultrasound_tracker_section_repair_backup_{stamp}.json"
    write_json(backup_path, backup)

    payload_path = OUTPUT_DIR / f"ultrasound_tracker_section_repair_payload_{stamp}.json"
    write_json(payload_path, {"plan": plan, "payload": payload})

    if not args.apply:
        preview_path = OUTPUT_DIR / f"ultrasound_tracker_section_repair_preview_{stamp}.json"
        write_json(
            preview_path,
            {
                "backupPath": str(backup_path),
                "payloadPath": str(payload_path),
                "existingSectionNames": existing_names,
                "intendedSectionNames": intended_names,
                "note": "ProgramStageSection dry-run is treated as unsafe on this instance because a dry-run probe persisted test sections on 2026-04-08.",
            },
        )
        return 0

    delete_results: list[dict[str, Any]] = []
    if existing_target_sections:
        for section in existing_target_sections:
            section_id = section.get("id")
            status, response = api.delete(f"programStageSections/{section_id}")
            delete_results.append(
                {
                    "id": section_id,
                    "name": section.get("name"),
                    "http": status,
                    "response": response,
                }
            )

    apply_status, apply_response = api.post(
        "metadata?importStrategy=CREATE_AND_UPDATE&atomicMode=ALL",
        payload,
    )
    apply_path = OUTPUT_DIR / f"ultrasound_tracker_section_repair_apply_{stamp}.json"

    verification = verify(api)
    accountability = {
        "timestamp": stamp,
        "instanceUrl": api.base_url,
        "objectIdsTouched": {
            "program": TARGET_PROGRAM_ID,
            "stage": TARGET_STAGE_ID,
            "sectionIds": ids,
        },
        "backupArtifactPath": str(backup_path),
        "payloadPath": str(payload_path),
        "dryRunPath": None,
        "applySummary": {"http": apply_status, "response": apply_response},
        "deleteResults": delete_results,
        "verificationSummary": verification,
        "sharingVerificationSummary": {
            "programSharing": target_program.get("sharing"),
            "stageSharing": target_stage.get("sharing"),
        },
        "protectedSurfacesTouched": True,
        "userApprovalObtained": True,
        "notes": [
            "Section headings/order were aligned to the live ultrasound event program, excluding Patient Demographics because those fields now live as TEAs.",
            "ProgramStageSection dry-run was skipped because a dry-run probe persisted test sections on this instance earlier on 2026-04-08.",
        ],
    }
    write_json(apply_path, accountability)

    if apply_status != 200:
        raise SystemExit(f"Apply failed: HTTP {apply_status}")

    if not verification["targetStageSectionsViaCollection"]:
        raise SystemExit(
            "Section import returned HTTP 200 but no target tracker sections were visible in verification. "
            f"See {apply_path}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
