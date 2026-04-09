#!/usr/bin/env python3
"""
Restore aggregate dataset structure (dataSetElements + section dataElements) from a backup export.

Why:
- If dataSetElements or section->dataElements links are missing, aggregate forms can render empty and
  data entry won't persist correctly in analytics/visualizations.
- DHIS2 metadata import requires `Section.dataSet` when importing Sections.

Safety:
- This script defaults to dry-run only.
- It writes a timestamped report payload + import report into docs/seed-extracted/POCUS workbook_xlsx_xml/.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


OUT_DIR = Path("docs/seed-extracted/POCUS workbook_xlsx_xml")


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def _load_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _normalize_base_url(base_url: str) -> str:
    base = (base_url or "").strip().rstrip("/")
    if base.endswith("/api"):
        base = base[: -len("/api")]
    return base


def _norm(s: Any) -> str:
    return (s or "").strip()


@dataclass(frozen=True)
class Dhis2:
    base_url: str
    auth_header: Dict[str, str]

    @staticmethod
    def from_config(path: str) -> "Dhis2":
        cfg = _load_json(path)
        base = _normalize_base_url(cfg["base_url"])
        username = cfg["username"]
        password = cfg["password"]
        token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        headers = {
            "Authorization": f"Basic {token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        return Dhis2(base_url=base, auth_header=headers)

    def get(self, api_path: str, params: Optional[dict] = None, timeout: int = 120) -> Any:
        url = self.base_url + api_path
        if params:
            url += "?" + urllib.parse.urlencode(params, doseq=True)
        req = urllib.request.Request(url, headers=self.auth_header, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.load(resp)

    def post(self, api_path: str, params: Optional[dict], payload: dict, timeout: int = 240) -> Any:
        url = self.base_url + api_path
        if params:
            url += "?" + urllib.parse.urlencode(params, doseq=True)
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, headers=self.auth_header, method="POST", data=body)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return {"httpStatus": resp.status, "payload": json.load(resp)}
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except Exception:
                parsed = {"raw": raw.decode("utf-8", errors="replace")}
            return {"httpStatus": e.code, "payload": parsed}


def _pick_dataset_ids(backup: dict, requested_ids: List[str]) -> List[str]:
    ids_in_backup = []
    for ds in backup.get("dataSets") or []:
        ds_id = _norm(ds.get("id"))
        if ds_id:
            ids_in_backup.append(ds_id)
    ids_in_backup = sorted(set(ids_in_backup))
    if requested_ids:
        return [ds_id for ds_id in requested_ids if ds_id in ids_in_backup]
    return ids_in_backup


def build_restore_payload(api: Dhis2, backup: dict, dataset_ids: List[str]) -> dict:
    by_id = {(_norm(ds.get("id"))): ds for ds in (backup.get("dataSets") or []) if isinstance(ds, dict)}

    datasets_out: List[dict] = []
    sections_out: List[dict] = []

    for ds_id in dataset_ids:
        src = by_id.get(ds_id) or {}

        # Pull current live dataset body so we don't wipe required/share fields.
        live = api.get(
            f"/api/dataSets/{ds_id}",
            {
                "fields": ",".join(
                    [
                        "id",
                        "name",
                        "shortName",
                        "periodType",
                        "dataEntryForm[id,name]",
                        "publicAccess",
                        "externalAccess",
                        "userGroupAccesses[id,access,userGroup[id,name]]",
                        "userAccesses[id,access,user[id,name]]",
                    ]
                )
            },
        )
        if not isinstance(live, dict):
            raise RuntimeError(f"Unexpected live dataset payload for {ds_id}: {type(live)}")

        # Restore join links.
        dse = []
        for row in src.get("dataSetElements") or []:
            if not isinstance(row, dict):
                continue
            de = row.get("dataElement") or {}
            de_id = _norm(de.get("id"))
            if not de_id:
                continue
            dse.append({"dataElement": {"id": de_id}})

        # Keep the dataset pointing to its form (even if form HTML will be fixed later).
        dataset_out = {
            "id": ds_id,
            "name": _norm(live.get("name")),
            "shortName": _norm(live.get("shortName")),
            "periodType": _norm(live.get("periodType")),
            "dataEntryForm": {"id": _norm((live.get("dataEntryForm") or {}).get("id"))}
            if _norm((live.get("dataEntryForm") or {}).get("id"))
            else None,
            "publicAccess": live.get("publicAccess"),
            "externalAccess": live.get("externalAccess"),
            "userGroupAccesses": live.get("userGroupAccesses") or [],
            "userAccesses": live.get("userAccesses") or [],
            "dataSetElements": dse,
        }
        if dataset_out.get("dataEntryForm") is None:
            dataset_out.pop("dataEntryForm", None)
        datasets_out.append(dataset_out)

        for sec in src.get("sections") or []:
            if not isinstance(sec, dict):
                continue
            sec_id = _norm(sec.get("id"))
            if not sec_id:
                continue
            de_ids = []
            for de in sec.get("dataElements") or []:
                if not isinstance(de, dict):
                    continue
                de_id = _norm(de.get("id"))
                if de_id:
                    de_ids.append(de_id)
            sections_out.append(
                {
                    "id": sec_id,
                    "name": _norm(sec.get("name")),
                    "sortOrder": sec.get("sortOrder"),
                    # Required by DHIS2 import validation.
                    "dataSet": {"id": ds_id},
                    "dataElements": [{"id": de_id} for de_id in de_ids],
                }
            )

    # Clean None sortOrder values so DHIS2 doesn't choke on explicit nulls.
    for sec in sections_out:
        if sec.get("sortOrder") is None:
            sec.pop("sortOrder", None)

    payload = {"dataSets": datasets_out, "sections": sections_out}
    return payload


def write_report(path: Path, report: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.json")
    parser.add_argument(
        "--backup",
        default="docs/seed-extracted/POCUS workbook_xlsx_xml/aggregate_dataset_backup_2026-03-23T14-50-08Z.json",
        help="Path to the aggregate dataset backup JSON (created pre-regression).",
    )
    parser.add_argument(
        "--dataset-ids",
        default="",
        help="Comma-separated dataset ids to restore (defaults to all datasets in the backup).",
    )
    parser.add_argument("--apply", action="store_true", help="Run a non-dry-run import after a successful dry-run.")
    args = parser.parse_args()

    api = Dhis2.from_config(args.config)
    backup = _load_json(args.backup)
    requested = [_norm(x) for x in args.dataset_ids.split(",") if _norm(x)]
    dataset_ids = _pick_dataset_ids(backup, requested)
    if not dataset_ids:
        raise SystemExit("No matching dataset ids found in backup.")

    stamp = _utc_stamp()
    report_path = OUT_DIR / f"aggregate_dataset_restore_{'apply' if args.apply else 'dryrun'}_{stamp}.json"

    restore_payload = build_restore_payload(api, backup, dataset_ids)

    dry = api.post(
        "/api/metadata",
        {"importStrategy": "CREATE_AND_UPDATE", "atomicMode": "ALL", "dryRun": "true"},
        restore_payload,
    )
    apply = {"httpStatus": 0, "payload": {"status": "skipped"}}
    if args.apply and int(dry.get("httpStatus") or 0) == 200:
        apply = api.post(
            "/api/metadata",
            {"importStrategy": "CREATE_AND_UPDATE", "atomicMode": "ALL", "dryRun": "false"},
            restore_payload,
        )

    report = {
        "generatedAtUtc": stamp,
        "instance": api.base_url,
        "backupPath": args.backup,
        "datasetIds": dataset_ids,
        "restorePayload": restore_payload,
        "dryRun": dry,
        "apply": apply,
    }
    write_report(report_path, report)
    sys.stdout.write(json.dumps({"report": str(report_path), "dryHttp": dry.get("httpStatus"), "applyHttp": apply.get("httpStatus")}, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

