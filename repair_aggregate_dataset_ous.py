#!/usr/bin/env python3
"""
Reattach aggregate datasets to facility org units on the live POCUS/POC QA instance.

Scope:
- only adds missing dataset organisationUnits
- does not touch sharing
- does not touch form HTML/CSS
- writes fresh backup + accountability artifacts before and after mutation
"""

from __future__ import annotations

import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


OUT_DIR = Path("docs/seed-extracted/POCUS workbook_xlsx_xml")
DATASET_IDS = ["cvbuXhPaoXv", "kiRLtIkWxiT"]


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def load_config(path: str = "config.json") -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


class Api:
    def __init__(self, base_url: str, username: str, password: str):
        base = base_url.strip().rstrip("/")
        if base.endswith("/api"):
            base = base[:-4]
        token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        self.base = base
        self.headers = {
            "Authorization": f"Basic {token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        payload: dict[str, Any] | None = None,
        timeout: int = 120,
    ) -> tuple[int, Any]:
        url = self.base + path
        if params:
            url += "?" + urllib.parse.urlencode(params, doseq=True)
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, headers=self.headers, method=method, data=data)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                return resp.status, json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw)
            except Exception:
                parsed = {"raw": raw}
            return exc.code, parsed


def discover_facility_ou_ids(api: Api) -> set[str]:
    status, payload = api.request(
        "GET",
        "/api/programs",
        {
            "paging": "false",
            "filter": "name:ilike:POC",
            "fields": "id,name,organisationUnits[id,name,level,children[id]]",
        },
    )
    if status != 200:
        raise RuntimeError(f"Failed to fetch programs: {status} {payload}")

    all_ous: dict[str, dict[str, Any]] = {}
    for program in payload.get("programs") or []:
        for ou in program.get("organisationUnits") or []:
            ou_id = (ou or {}).get("id")
            if ou_id:
                all_ous[ou_id] = ou

    levels = [ou.get("level") for ou in all_ous.values() if isinstance(ou.get("level"), int)]
    max_level = max(levels) if levels else None
    facility_ou_ids: set[str] = set()
    for ou_id, ou in all_ous.items():
        children = ou.get("children") or []
        if max_level is not None and ou.get("level") == max_level:
            facility_ou_ids.add(ou_id)
        elif len(children) == 0:
            facility_ou_ids.add(ou_id)
    if not facility_ou_ids:
        facility_ou_ids = set(all_ous.keys())
    return facility_ou_ids


def fetch_dataset(api: Api, dataset_id: str) -> dict[str, Any]:
    fields = (
        "id,name,lastUpdated,lastUpdatedBy[id,name,username],"
        "organisationUnits[id,name,level,path],"
        "dataEntryForm[id,name,lastUpdated],"
        "sections[id,name,sortOrder,dataElements[id,name]],"
        "dataSetElements[dataElement[id,name]],"
        "publicAccess,externalAccess,"
        "userGroupAccesses[id,access,userGroup[id,name]],"
        "userAccesses[id,access,user[id,name]],"
        "sharing"
    )
    status, payload = api.request("GET", f"/api/dataSets/{dataset_id}", {"fields": fields})
    if status != 200:
        raise RuntimeError(f"Failed to fetch dataset {dataset_id}: {status} {payload}")
    return payload


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cfg = load_config()
    api = Api(cfg["base_url"], cfg["username"], cfg["password"])
    target_ou_ids = discover_facility_ou_ids(api)
    if not target_ou_ids:
        raise SystemExit("No target facility org units discovered; aborting.")

    pre_backup = {
        "generatedAtUtc": utc_stamp(),
        "instance": api.base,
        "scope": {"dataSets": DATASET_IDS},
        "targetFacilityOuCount": len(target_ou_ids),
        "targetFacilityOuIds": sorted(target_ou_ids),
        "dataSets": [fetch_dataset(api, dsid) for dsid in DATASET_IDS],
    }
    backup_path = OUT_DIR / f"aggregate_dataset_ou_backup_pre_repair_{utc_stamp()}.json"
    backup_path.write_text(json.dumps(pre_backup, indent=2) + "\n", encoding="utf-8")

    ops: list[dict[str, Any]] = []
    for ds in pre_backup["dataSets"]:
        dsid = ds["id"]
        current = {ou["id"] for ou in (ds.get("organisationUnits") or []) if isinstance(ou, dict) and ou.get("id")}
        for ou_id in sorted(target_ou_ids - current):
            status, payload = api.request("POST", f"/api/dataSets/{dsid}/organisationUnits/{ou_id}", payload={})
            ops.append(
                {
                    "op": "add",
                    "dataSetId": dsid,
                    "orgUnitId": ou_id,
                    "http": status,
                    "response": payload,
                }
            )

    verification: list[dict[str, Any]] = []
    for dsid in DATASET_IDS:
        status, payload = api.request("GET", f"/api/dataSets/{dsid}", {"fields": "id,name,organisationUnits[id]"})
        if status != 200:
            raise RuntimeError(f"Failed to verify dataset {dsid}: {status} {payload}")
        current = {ou["id"] for ou in (payload.get("organisationUnits") or []) if isinstance(ou, dict) and ou.get("id")}
        verification.append(
            {
                "dataSetId": dsid,
                "dataSetName": payload.get("name"),
                "ouCountAfter": len(current),
                "missingAfter": sorted(target_ou_ids - current),
                "extraAfter": sorted(current - target_ou_ids),
                "status": "ok" if target_ou_ids.issubset(current) else "mismatch",
            }
        )

    accountability = {
        "timestampUtc": utc_stamp(),
        "instance": api.base,
        "mutation": "Reattached missing facility org units to aggregate datasets only",
        "protectedSurfacesTouched": False,
        "sharingChanged": False,
        "userApprovalContext": (
            "User requested investigation and to ensure aggregate dataset reattachment is done properly, "
            "then clarified that sharing had already been restored manually."
        ),
        "backupArtifact": str(backup_path),
        "targetFacilityOuCount": len(target_ou_ids),
        "targetFacilityOuIds": sorted(target_ou_ids),
        "ops": ops,
        "verification": verification,
    }
    accountability_path = OUT_DIR / f"aggregate_dataset_ou_repair_accountability_{utc_stamp()}.json"
    accountability_path.write_text(json.dumps(accountability, indent=2) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "backup": str(backup_path),
                "accountability": str(accountability_path),
                "targetFacilityOuCount": len(target_ou_ids),
                "addsAttempted": len(ops),
                "verification": verification,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
