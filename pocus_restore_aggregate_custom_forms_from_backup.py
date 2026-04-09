#!/usr/bin/env python3
"""
Restore aggregate dataset custom-form HTML from a backup artifact without touching dataset structure.

This is a recovery tool intended for cases where a form rebuild introduced regressions. It:
- loads htmlCode bodies from a backup JSON that contains `dataEntryForms`
- preserves current live sharing for each form (publicAccess/userGroupAccesses/etc)
- imports only `dataEntryForms` via /api/metadata (dry-run by default)
"""

from __future__ import annotations

import argparse
import base64
import json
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
        token = base64.b64encode(f"{cfg['username']}:{cfg['password']}".encode("utf-8")).decode("ascii")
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.json")
    parser.add_argument(
        "--backup",
        default="docs/seed-extracted/POCUS workbook_xlsx_xml/aggregate_custom_forms_backup_pre_rebuild_2026-03-23T15-21-52Z.json",
        help="Backup JSON containing dataEntryForms with htmlCode bodies.",
    )
    parser.add_argument("--form-ids", default="", help="Comma-separated form ids to restore (defaults to all in backup).")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    api = Dhis2.from_config(args.config)
    backup = _load_json(args.backup)
    forms = [f for f in (backup.get("dataEntryForms") or []) if isinstance(f, dict)]
    if not forms:
        raise SystemExit("Backup does not contain dataEntryForms.")

    requested = {_norm(x) for x in args.form_ids.split(",") if _norm(x)}
    if requested:
        forms = [f for f in forms if _norm(f.get("id")) in requested]
    if not forms:
        raise SystemExit("No matching forms found in backup.")

    payload_forms: List[dict] = []
    for f in forms:
        fid = _norm(f.get("id"))
        html = f.get("htmlCode") or ""
        if not fid:
            continue
        # Preserve current live sharing so rollback doesn't break access.
        live = api.get(
            "/api/dataEntryForms/" + fid,
            {
                "fields": ",".join(
                    [
                        "id",
                        "name",
                        "publicAccess",
                        "externalAccess",
                        "userGroupAccesses[id,access,userGroup[id,name]]",
                        "userAccesses[id,access,user[id,name]]",
                    ]
                )
            },
        )
        if not isinstance(live, dict):
            raise RuntimeError(f"Unexpected live form payload for {fid}: {type(live)}")
        payload_forms.append(
            {
                "id": fid,
                "name": _norm(live.get("name")) or _norm(f.get("name")) or fid,
                "htmlCode": html,
                "publicAccess": live.get("publicAccess"),
                "externalAccess": live.get("externalAccess"),
                "userGroupAccesses": live.get("userGroupAccesses") or [],
                "userAccesses": live.get("userAccesses") or [],
            }
        )

    import_payload = {"dataEntryForms": payload_forms}
    stamp = _utc_stamp()
    report_path = OUT_DIR / f"aggregate_custom_forms_restore_{'apply' if args.apply else 'dryrun'}_{stamp}.json"
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    dry = api.post(
        "/api/metadata",
        {"importStrategy": "CREATE_AND_UPDATE", "atomicMode": "ALL", "dryRun": "true"},
        import_payload,
    )
    apply = {"httpStatus": 0, "payload": {"status": "skipped"}}
    if args.apply and int(dry.get("httpStatus") or 0) == 200:
        apply = api.post(
            "/api/metadata",
            {"importStrategy": "CREATE_AND_UPDATE", "atomicMode": "ALL", "dryRun": "false"},
            import_payload,
        )

    report = {
        "generatedAtUtc": stamp,
        "instance": api.base_url,
        "backupPath": args.backup,
        "formIds": [_norm(x.get("id")) for x in payload_forms],
        "restorePayload": import_payload,
        "dryRun": dry,
        "apply": apply,
    }
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    sys.stdout.write(json.dumps({"report": str(report_path), "dryHttp": dry.get("httpStatus"), "applyHttp": apply.get("httpStatus")}, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

