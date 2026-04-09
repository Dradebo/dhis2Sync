#!/usr/bin/env python3
"""
Generate an implicit-grouping report for POCUS forms.

This report infers nested/question grouping from:
- Data element name numbering (e.g., "2f. ii) a) ...")
- Data element category combinations (for dataset/table rendering nuance)

Output is a JSON file under docs/seed-extracted/POCUS workbook_xlsx_xml/.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pocus_repair_forms_and_ou import (
    DEFAULT_DATASET_IDS,
    UID_RE,
    Dhis2Api,
    canonical_label_from_de_name,
    infer_group_key_from_de_name,
    infer_parent_and_sub_from_label,
    normalize,
)


OUTPUT_DIR = Path("docs/seed-extracted/POCUS workbook_xlsx_xml")


def list_from_payload(payload: Any, key: str) -> list[dict[str, Any]]:
    if isinstance(payload, dict) and isinstance(payload.get(key), list):
        return [x for x in payload[key] if isinstance(x, dict)]
    return []


def fetch_programs(api: Dhis2Api, prefix: str) -> list[dict[str, Any]]:
    fields = (
        "id,name,programStages[id,name,repeatable,dataEntryForm[id,name],"
        "programStageDataElements[sortOrder,dataElement[id,name]]]"
    )
    path = f"programs.json?paging=false&fields={fields}&filter=name:ilike:{prefix}"
    resp = api.get(path)
    return list_from_payload(resp.payload, "programs") if resp.status == 200 else []


def fetch_datasets(api: Dhis2Api, prefix: str, dataset_ids: list[str]) -> list[dict[str, Any]]:
    fields = (
        "id,name,shortName,dataEntryForm[id,name],"
        "categoryCombo[id,name,categoryOptionCombos[id,name]],"
        "dataSetElements[dataElement[id,name,categoryCombo[id,name,categoryOptionCombos[id,name]]]]"
    )
    clean_ids = [normalize(x) for x in dataset_ids if UID_RE.match(normalize(x))]
    if clean_ids:
        path = f"dataSets.json?paging=false&fields={fields}&filter=id:in:[{','.join(clean_ids)}]"
        resp = api.get(path)
        if resp.status == 200:
            return list_from_payload(resp.payload, "dataSets")

    path = f"dataSets.json?paging=false&fields={fields}&filter=name:ilike:{prefix}"
    resp = api.get(path)
    return list_from_payload(resp.payload, "dataSets") if resp.status == 200 else []


def group_summary(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        key = normalize(row.get("groupKey")) or "ungrouped"
        groups.setdefault(key, []).append(row)

    out: list[dict[str, Any]] = []
    for key, items in sorted(groups.items(), key=lambda kv: (kv[0] == "ungrouped", kv[0])):
        coc_counts = sorted({int(x.get("categoryOptionComboCount") or 0) for x in items})
        out.append(
            {
                "groupKey": key,
                "count": len(items),
                "categoryOptionComboCounts": coc_counts,
                "example": {
                    "deId": items[0].get("deId"),
                    "deName": items[0].get("deName"),
                    "parentLabel": items[0].get("parentLabel"),
                    "subLabel": items[0].get("subLabel"),
                },
            }
        )
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate implicit grouping report from DE names + category combos.")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--prefix", default="POCUS")
    parser.add_argument("--dataset-ids", default=",".join(DEFAULT_DATASET_IDS))
    parser.add_argument("--report", default="")
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    base_url = os.getenv("QA_DHIS2_URL", config.get("base_url", "")).strip()
    username = os.getenv("QA_DHIS2_USERNAME", config.get("username", "")).strip()
    password = os.getenv("QA_DHIS2_PASSWORD", config.get("password", "")).strip()
    if not (base_url and username and password):
        raise SystemExit("Missing DHIS2 credentials")

    api = Dhis2Api(base_url, username, password)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    report_path = Path(args.report) if normalize(args.report) else OUTPUT_DIR / f"pocus_implicit_grouping_{stamp}.json"

    prefix = normalize(args.prefix) or "POCUS"
    dataset_ids = [normalize(x) for x in args.dataset_ids.split(",") if normalize(x)]

    programs = fetch_programs(api, prefix)
    datasets = fetch_datasets(api, prefix, dataset_ids)

    stage_reports: list[dict[str, Any]] = []
    for program in programs:
        for stage in program.get("programStages") or []:
            stage_id = normalize(stage.get("id"))
            if not UID_RE.match(stage_id):
                continue
            rows: list[dict[str, Any]] = []
            links = sorted(
                [x for x in (stage.get("programStageDataElements") or []) if isinstance(x, dict)],
                key=lambda row: row.get("sortOrder") if isinstance(row.get("sortOrder"), int) else 10**6,
            )
            for link in links:
                de = link.get("dataElement") or {}
                de_id = normalize(de.get("id"))
                de_name = normalize(de.get("name"))
                if not UID_RE.match(de_id):
                    continue
                group_key = infer_group_key_from_de_name(de_name)
                label = canonical_label_from_de_name(de_name)
                parent, sub = infer_parent_and_sub_from_label(label)
                rows.append(
                    {
                        "sortOrder": link.get("sortOrder"),
                        "deId": de_id,
                        "deName": de_name,
                        "groupKey": group_key,
                        "parentLabel": parent,
                        "subLabel": sub,
                    }
                )
            stage_reports.append(
                {
                    "ownerType": "stage",
                    "programId": normalize(program.get("id")),
                    "programName": normalize(program.get("name")),
                    "stageId": stage_id,
                    "stageName": normalize(stage.get("name")),
                    "formId": normalize((stage.get("dataEntryForm") or {}).get("id")),
                    "dataElementCount": len(rows),
                    "groupSummary": group_summary(rows),
                    "items": rows,
                }
            )

    dataset_reports: list[dict[str, Any]] = []
    for ds in datasets:
        ds_id = normalize(ds.get("id"))
        if not UID_RE.match(ds_id):
            continue

        default_cocs = ((ds.get("categoryCombo") or {}).get("categoryOptionCombos")) or []
        default_coc_ids = [normalize(x.get("id")) for x in default_cocs if UID_RE.match(normalize(x.get("id")))]
        default_coc_names = {normalize(x.get("id")): normalize(x.get("name")) for x in default_cocs if UID_RE.match(normalize(x.get("id")))}

        rows: list[dict[str, Any]] = []
        for dse in ds.get("dataSetElements") or []:
            de = (dse or {}).get("dataElement") or {}
            de_id = normalize(de.get("id"))
            de_name = normalize(de.get("name"))
            if not UID_RE.match(de_id):
                continue

            group_key = infer_group_key_from_de_name(de_name)
            label = canonical_label_from_de_name(de_name)
            parent, sub = infer_parent_and_sub_from_label(label)

            cocs = ((de.get("categoryCombo") or {}).get("categoryOptionCombos")) or []
            coc_ids = [normalize(x.get("id")) for x in cocs if UID_RE.match(normalize(x.get("id")))]
            if not coc_ids:
                coc_ids = list(default_coc_ids)
            rows.append(
                {
                    "deId": de_id,
                    "deName": de_name,
                    "groupKey": group_key,
                    "parentLabel": parent,
                    "subLabel": sub,
                    "categoryOptionComboCount": len(coc_ids),
                    "categoryOptionCombos": [{"id": x, "name": normalize(default_coc_names.get(x))} for x in coc_ids],
                }
            )

        dataset_reports.append(
            {
                "ownerType": "dataset",
                "dataSetId": ds_id,
                "dataSetName": normalize(ds.get("name")),
                "formId": normalize((ds.get("dataEntryForm") or {}).get("id")),
                "dataElementCount": len(rows),
                "defaultCategoryOptionComboCount": len(default_coc_ids),
                "groupSummary": group_summary(rows),
                "items": rows,
            }
        )

    report = {
        "timestamp_utc": stamp,
        "instance": api.base,
        "prefix": prefix,
        "stages": stage_reports,
        "datasets": dataset_reports,
    }

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Wrote report: {report_path}")
    print(f"Summary: stages={len(stage_reports)}, datasets={len(dataset_reports)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

