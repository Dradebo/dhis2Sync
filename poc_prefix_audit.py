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


UID_RE = __import__("re").compile(r"^[A-Za-z][A-Za-z0-9]{10}$")
OSCE_STAGE_NAME = "POCUS - OSCE Evaluation"


class Api:
    def __init__(self, base_url: str, username: str, password: str, timeout: int = 120):
        base = base_url.strip().rstrip("/")
        if base.endswith("/api"):
            base = base[:-4]
        self.base = base
        token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        self.headers = {"Authorization": f"Basic {token}", "Accept": "application/json"}
        self.timeout = timeout

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> tuple[int, Any]:
        url = f"{self.base}/api/{path.lstrip('/')}"
        data = None
        headers = dict(self.headers)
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
        parsed: Any
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {"raw": raw[:4000]}
        return status, parsed

    def get(self, path: str) -> tuple[int, Any]:
        return self.request("GET", path)

    def post(self, path: str, payload: dict[str, Any]) -> tuple[int, Any]:
        return self.request("POST", path, payload)

    def put(self, path: str, payload: dict[str, Any]) -> tuple[int, Any]:
        return self.request("PUT", path, payload)


def normalize(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def load_config(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def collect_live_des(api: Api, prefix: str) -> list[dict[str, Any]]:
    quoted = urllib.parse.quote(prefix)
    status, payload = api.get(
        "programs.json?paging=false"
        f"&filter=name:ilike:{quoted}"
        "&fields=id,name,programStages[id,name,programStageDataElements[dataElement[id,name,shortName,code,formName,description]]]"
    )
    if status != 200:
        raise SystemExit(f"Failed to load programs: HTTP {status}")
    programs = payload.get("programs") or []

    status, payload = api.get(
        "dataSets.json?paging=false"
        f"&filter=name:ilike:{quoted}"
        "&fields=id,name,dataSetElements[dataElement[id,name,shortName,code,formName,description]]"
    )
    if status != 200:
        raise SystemExit(f"Failed to load datasets: HTTP {status}")
    datasets = payload.get("dataSets") or []

    seen: dict[str, dict[str, Any]] = {}
    for program in programs:
        for stage in program.get("programStages") or []:
            owner = normalize(stage.get("name"))
            for row in stage.get("programStageDataElements") or []:
                de = row.get("dataElement") or {}
                de_id = normalize(de.get("id"))
                if not UID_RE.match(de_id):
                    continue
                entry = seen.setdefault(
                    de_id,
                    {
                        "id": de_id,
                        "name": normalize(de.get("name")),
                        "shortName": normalize(de.get("shortName")),
                        "code": normalize(de.get("code")),
                        "formName": normalize(de.get("formName")),
                        "description": normalize(de.get("description")),
                        "owners": set(),
                    },
                )
                entry["owners"].add(owner)
    for dataset in datasets:
        owner = normalize(dataset.get("name"))
        for row in dataset.get("dataSetElements") or []:
            de = row.get("dataElement") or {}
            de_id = normalize(de.get("id"))
            if not UID_RE.match(de_id):
                continue
            entry = seen.setdefault(
                de_id,
                {
                    "id": de_id,
                    "name": normalize(de.get("name")),
                    "shortName": normalize(de.get("shortName")),
                    "code": normalize(de.get("code")),
                    "formName": normalize(de.get("formName")),
                    "description": normalize(de.get("description")),
                    "owners": set(),
                },
            )
            entry["owners"].add(owner)

    rows: list[dict[str, Any]] = []
    for row in seen.values():
        owners = sorted(row["owners"])
        name = row["name"]
        short_name = row["shortName"]
        if name.startswith("POCUS"):
            bucket = "rename_POCUS_to_POC"
            proposed_name = name.replace("POCUS", "POC", 1)
            proposed_short_name = short_name.replace("POCUS", "POC", 1) if short_name.startswith("POCUS") else short_name
        elif OSCE_STAGE_NAME in owners:
            bucket = "prefix_OSCE_for_search"
            proposed_name = f"POC - OSCE - {name}"
            proposed_short_name = short_name
        else:
            bucket = "review_manual"
            proposed_name = name
            proposed_short_name = short_name
        rows.append(
            {
                "id": row["id"],
                "name": name,
                "shortName": short_name,
                "code": row["code"],
                "formName": row["formName"],
                "owners": owners,
                "bucket": bucket,
                "proposedName": proposed_name,
                "proposedShortName": proposed_short_name,
            }
        )
    return sorted(rows, key=lambda x: (x["bucket"], x["name"]))


def write_markdown(path: Path, rows: list[dict[str, Any]], stamp: str) -> None:
    summary: dict[str, int] = {}
    for row in rows:
        summary[row["bucket"]] = summary.get(row["bucket"], 0) + 1
    lines = [
        "# POC Prefix Audit",
        "",
        f"Date: {stamp}",
        "",
        "## Summary",
        "",
    ]
    for key in sorted(summary):
        lines.append(f"- `{key}`: `{summary[key]}`")
    lines.extend(
        [
            "",
            "## Rules",
            "",
            "- `formName` is preserved to avoid user-facing label drift.",
            "- `name` is the primary search prefix target.",
            "- `shortName` only changes when it already starts with `POCUS`.",
            "",
            "## Rows",
            "",
            "| UID | Bucket | Current name | Proposed name | Owners |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for row in rows:
        owners = ", ".join(row["owners"])
        lines.append(
            f"| `{row['id']}` | `{row['bucket']}` | {row['name']} | {row['proposedName']} | {owners} |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit and optionally apply live DE prefix changes from POCUS to POC.")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--prefix", default="POCUS")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--report-json", default="")
    parser.add_argument("--report-md", default="")
    args = parser.parse_args()

    config = load_config(Path(args.config))
    base_url = os.getenv("QA_DHIS2_URL", config.get("base_url", "")).strip()
    username = os.getenv("QA_DHIS2_USERNAME", config.get("username", "")).strip()
    password = os.getenv("QA_DHIS2_PASSWORD", config.get("password", "")).strip()
    if not base_url or not username or not password:
        raise SystemExit("Missing DHIS2 credentials")

    api = Api(base_url, username, password)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    report_json = Path(args.report_json) if args.report_json else Path(
        f"docs/seed-extracted/POCUS workbook_xlsx_xml/poc_prefix_audit_{stamp}.json"
    )
    report_md = Path(args.report_md) if args.report_md else Path(
        f"docs/seed-extracted/POCUS workbook_xlsx_xml/poc_prefix_audit_{stamp}.md"
    )

    rows = collect_live_des(api, args.prefix)
    rename_rows = [row for row in rows if row["bucket"] in {"rename_POCUS_to_POC", "prefix_OSCE_for_search"}]
    report = {
        "timestamp_utc": stamp,
        "instance": api.base,
        "summary": {
            "totalDistinctDataElements": len(rows),
            "renameCount": len(rename_rows),
            "rename_POCUS_to_POC": sum(1 for row in rows if row["bucket"] == "rename_POCUS_to_POC"),
            "prefix_OSCE_for_search": sum(1 for row in rows if row["bucket"] == "prefix_OSCE_for_search"),
            "review_manual": sum(1 for row in rows if row["bucket"] == "review_manual"),
        },
        "rows": rows,
    }

    if args.apply and rename_rows:
        apply_rows: list[dict[str, Any]] = []
        for row in rename_rows:
            status, payload = api.get(f"dataElements/{row['id']}.json")
            if status != 200 or not isinstance(payload, dict):
                apply_rows.append({"id": row["id"], "http": status, "status": "fetch_failed"})
                continue
            payload["name"] = row["proposedName"]
            payload["shortName"] = row["proposedShortName"] or row["shortName"] or row["proposedName"][:50]
            status, response = api.put(f"dataElements/{row['id']}", payload)
            apply_rows.append({"id": row["id"], "http": status, "response": response})
        report["apply"] = {
            "http": 200 if all(row.get("http") in {200, 204} for row in apply_rows) else 409,
            "rows": apply_rows,
        }

    report_json.parent.mkdir(parents=True, exist_ok=True)
    report_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_markdown(report_md, rows, stamp)
    print(f"Wrote JSON audit: {report_json}")
    print(f"Wrote Markdown audit: {report_md}")
    if args.apply:
        apply = report.get("apply") or {}
        print(f"Apply HTTP: {apply.get('http', 'skipped')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
