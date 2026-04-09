#!/usr/bin/env python3
"""
Build a customized-vs-live form alignment matrix for POCUS forms.

The matrix compares, for each POCUS stage/data set form:
1) Expected DE order from customized source layouts (payload + previews).
2) Live metadata links (stage links / dataSetElements).
3) Live rendered form field order.

Each row is classified into one of:
- aligned
- missing_de
- de_exists_not_linked
- linked_not_rendered
- rendering_order_issue
- linked_not_in_expected
- rendered_not_linked
"""

from __future__ import annotations

import argparse
import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pocus_repair_forms_and_ou import (
    CURATED_LAYOUTS_PATH,
    DEFAULT_DATASET_IDS,
    INPUT_DATASET_RE,
    INPUT_STAGE_RE,
    PREVIEW_DIR,
    SOURCE_LAYOUT_PAYLOAD,
    UID_RE,
    Dhis2Api,
    load_source_layouts,
    normalize,
)


DEFAULT_OUTPUT_DIR = Path("docs/seed-extracted/POCUS workbook_xlsx_xml")


def list_from_payload(payload: Any, key: str) -> list[dict[str, Any]]:
    if isinstance(payload, dict) and isinstance(payload.get(key), list):
        return [x for x in payload[key] if isinstance(x, dict)]
    return []


def ordered_unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        v = normalize(value)
        if not UID_RE.match(v) or v in seen:
            continue
        seen.add(v)
        out.append(v)
    return out


def index_map(values: list[str]) -> dict[str, int]:
    return {value: i + 1 for i, value in enumerate(values)}


def parse_stage_rendered_ids(html_code: str) -> list[str]:
    return ordered_unique([de_id for de_id in INPUT_STAGE_RE.findall(html_code or "")])


def parse_dataset_rendered_ids(html_code: str) -> list[str]:
    return ordered_unique([de_id for de_id, _coc_id in INPUT_DATASET_RE.findall(html_code or "")])


def chunked(values: list[str], size: int) -> list[list[str]]:
    return [values[i : i + size] for i in range(0, len(values), size)]


def fetch_form_html(api: Dhis2Api, form_id: str) -> str:
    resp = api.get(f"dataEntryForms/{form_id}.json?fields=id,htmlCode")
    if resp.status != 200 or not isinstance(resp.payload, dict):
        return ""
    return normalize(resp.payload.get("htmlCode"))


def fetch_programs(api: Dhis2Api, prefix: str) -> list[dict[str, Any]]:
    fields = (
        "id,name,programStages[id,name,dataEntryForm[id,name],"
        "programStageDataElements[sortOrder,dataElement[id,name]]]"
    )
    path = f"programs.json?paging=false&fields={fields}&filter=name:ilike:{prefix}"
    resp = api.get(path)
    return list_from_payload(resp.payload, "programs") if resp.status == 200 else []


def fetch_datasets(api: Dhis2Api, prefix: str, dataset_ids: list[str]) -> list[dict[str, Any]]:
    fields = "id,name,dataEntryForm[id,name],dataSetElements[dataElement[id,name]]"
    if dataset_ids:
        clean_ids = [normalize(x) for x in dataset_ids if UID_RE.match(normalize(x))]
        if clean_ids:
            path = f"dataSets.json?paging=false&fields={fields}&filter=id:in:[{','.join(clean_ids)}]"
            resp = api.get(path)
            if resp.status == 200:
                return list_from_payload(resp.payload, "dataSets")
    path = f"dataSets.json?paging=false&fields={fields}&filter=name:ilike:{prefix}"
    resp = api.get(path)
    return list_from_payload(resp.payload, "dataSets") if resp.status == 200 else []


def fetch_data_elements_by_id(api: Dhis2Api, ids: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for batch in chunked(ids, 100):
        path = f"dataElements.json?paging=false&fields=id,name&filter=id:in:[{','.join(batch)}]"
        resp = api.get(path)
        if resp.status != 200:
            continue
        for row in list_from_payload(resp.payload, "dataElements"):
            de_id = normalize(row.get("id"))
            if UID_RE.match(de_id):
                out[de_id] = normalize(row.get("name"))
    return out


def classify_expected_row(
    de_id: str,
    misordered_ids: set[str],
    de_name_by_id: dict[str, str],
    linked_pos_by_id: dict[str, int],
    rendered_pos_by_id: dict[str, int],
) -> str:
    if de_id not in de_name_by_id:
        return "missing_de"
    if de_id not in linked_pos_by_id:
        return "de_exists_not_linked"
    if de_id not in rendered_pos_by_id:
        return "linked_not_rendered"
    if de_id in misordered_ids:
        return "rendering_order_issue"
    return "aligned"


def misordered_expected_ids(expected_ids: list[str], rendered_ids: list[str]) -> set[str]:
    expected_present = [x for x in expected_ids if x in rendered_ids]
    rendered_expected = [x for x in rendered_ids if x in expected_ids]
    if expected_present == rendered_expected:
        return set()
    exp_rank = index_map(expected_present)
    ren_rank = index_map(rendered_expected)
    return {de_id for de_id in exp_rank if de_id in ren_rank and exp_rank[de_id] != ren_rank[de_id]}


def build_matrix_rows(
    owner_type: str,
    owner_id: str,
    owner_name: str,
    form_id: str,
    source_type: str,
    expected_ids: list[str],
    expected_labels: dict[str, str],
    linked_ids: list[str],
    rendered_ids: list[str],
    de_name_by_id: dict[str, str],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    linked_pos_by_id = index_map(linked_ids)
    rendered_pos_by_id = index_map(rendered_ids)
    misordered_ids = misordered_expected_ids(expected_ids, rendered_ids)
    expected_set = set(expected_ids)

    for exp_pos, de_id in enumerate(expected_ids, start=1):
        status = classify_expected_row(de_id, misordered_ids, de_name_by_id, linked_pos_by_id, rendered_pos_by_id)
        rows.append(
            {
                "ownerType": owner_type,
                "ownerId": owner_id,
                "ownerName": owner_name,
                "formId": form_id,
                "sourceType": source_type,
                "deId": de_id,
                "sourceLabel": normalize(expected_labels.get(de_id)),
                "deName": normalize(de_name_by_id.get(de_id)),
                "expectedPos": exp_pos,
                "linkedPos": linked_pos_by_id.get(de_id, 0),
                "renderedPos": rendered_pos_by_id.get(de_id, 0),
                "status": status,
            }
        )

    for de_id in linked_ids:
        if de_id in expected_set:
            continue
        rows.append(
            {
                "ownerType": owner_type,
                "ownerId": owner_id,
                "ownerName": owner_name,
                "formId": form_id,
                "sourceType": source_type,
                "deId": de_id,
                "sourceLabel": "",
                "deName": normalize(de_name_by_id.get(de_id)),
                "expectedPos": 0,
                "linkedPos": linked_pos_by_id.get(de_id, 0),
                "renderedPos": rendered_pos_by_id.get(de_id, 0),
                "status": "linked_not_in_expected",
            }
        )

    for de_id in rendered_ids:
        if de_id in expected_set or de_id in linked_pos_by_id:
            continue
        rows.append(
            {
                "ownerType": owner_type,
                "ownerId": owner_id,
                "ownerName": owner_name,
                "formId": form_id,
                "sourceType": source_type,
                "deId": de_id,
                "sourceLabel": "",
                "deName": normalize(de_name_by_id.get(de_id)),
                "expectedPos": 0,
                "linkedPos": linked_pos_by_id.get(de_id, 0),
                "renderedPos": rendered_pos_by_id.get(de_id, 0),
                "status": "rendered_not_linked",
            }
        )

    return rows


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    columns = [
        "ownerType",
        "ownerId",
        "ownerName",
        "formId",
        "sourceType",
        "deId",
        "sourceLabel",
        "deName",
        "expectedPos",
        "linkedPos",
        "renderedPos",
        "status",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in columns})


def main() -> int:
    parser = argparse.ArgumentParser(description="Build POCUS customized-vs-live form alignment matrix.")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--prefix", default="")
    parser.add_argument("--preview-dir", default=str(PREVIEW_DIR))
    parser.add_argument("--source-layout-payload", default=str(SOURCE_LAYOUT_PAYLOAD))
    parser.add_argument("--curated-layouts", default=str(CURATED_LAYOUTS_PATH))
    parser.add_argument("--dataset-ids", default=",".join(DEFAULT_DATASET_IDS))
    parser.add_argument("--report-json", default="")
    parser.add_argument("--report-csv", default="")
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    base_url = os.getenv("QA_DHIS2_URL", config.get("base_url", "")).strip()
    username = os.getenv("QA_DHIS2_USERNAME", config.get("username", "")).strip()
    password = os.getenv("QA_DHIS2_PASSWORD", config.get("password", "")).strip()
    if not (base_url and username and password):
        raise SystemExit("Missing DHIS2 credentials")

    prefix = normalize(args.prefix) or normalize(config.get("prefix")) or "POCUS"
    dataset_ids = [normalize(x) for x in args.dataset_ids.split(",") if UID_RE.match(normalize(x))]

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    output_dir = DEFAULT_OUTPUT_DIR
    json_path = Path(args.report_json) if normalize(args.report_json) else output_dir / f"pocus_form_alignment_matrix_{stamp}.json"
    csv_path = Path(args.report_csv) if normalize(args.report_csv) else output_dir / f"pocus_form_alignment_matrix_{stamp}.csv"

    source_layouts, _question_map = load_source_layouts(
        Path(args.source_layout_payload),
        Path(args.preview_dir),
        Path(args.curated_layouts),
    )
    api = Dhis2Api(base_url, username, password)

    programs = fetch_programs(api, prefix)
    datasets = fetch_datasets(api, prefix, dataset_ids)

    owners: list[dict[str, Any]] = []
    all_de_ids: set[str] = set()

    for program in programs:
        for stage in (program.get("programStages") or []):
            if not isinstance(stage, dict):
                continue
            stage_id = normalize(stage.get("id"))
            form = stage.get("dataEntryForm") or {}
            form_id = normalize(form.get("id"))
            if not (UID_RE.match(stage_id) and UID_RE.match(form_id)):
                continue

            links = sorted(
                [x for x in (stage.get("programStageDataElements") or []) if isinstance(x, dict)],
                key=lambda row: row.get("sortOrder") if isinstance(row.get("sortOrder"), int) else 10**6,
            )
            linked_ids = ordered_unique([normalize((x.get("dataElement") or {}).get("id")) for x in links])
            html_code = fetch_form_html(api, form_id)
            rendered_ids = parse_stage_rendered_ids(html_code)
            layout = source_layouts.get(form_id) or {}
            expected_ids = ordered_unique(layout.get("order") or linked_ids)
            label_by_id = dict(layout.get("labelById") or {})
            source_type = "custom_layout" if layout.get("order") else "linked_fallback"

            all_de_ids.update(expected_ids)
            all_de_ids.update(linked_ids)
            all_de_ids.update(rendered_ids)
            owners.append(
                {
                    "ownerType": "programStage",
                    "ownerId": stage_id,
                    "ownerName": normalize(stage.get("name")),
                    "formId": form_id,
                    "sourceType": source_type,
                    "expectedIds": expected_ids,
                    "expectedLabels": label_by_id,
                    "linkedIds": linked_ids,
                    "renderedIds": rendered_ids,
                }
            )

    for dataset in datasets:
        ds_id = normalize(dataset.get("id"))
        form = dataset.get("dataEntryForm") or {}
        form_id = normalize(form.get("id"))
        if not (UID_RE.match(ds_id) and UID_RE.match(form_id)):
            continue
        linked_ids = ordered_unique(
            [
                normalize(((row.get("dataElement") or {}).get("id")))
                for row in (dataset.get("dataSetElements") or [])
                if isinstance(row, dict)
            ]
        )
        html_code = fetch_form_html(api, form_id)
        rendered_ids = parse_dataset_rendered_ids(html_code)
        layout = source_layouts.get(form_id) or {}
        expected_ids = ordered_unique(layout.get("order") or linked_ids)
        label_by_id = dict(layout.get("labelById") or {})
        source_type = "custom_layout" if layout.get("order") else "linked_fallback"

        all_de_ids.update(expected_ids)
        all_de_ids.update(linked_ids)
        all_de_ids.update(rendered_ids)
        owners.append(
            {
                "ownerType": "dataSet",
                "ownerId": ds_id,
                "ownerName": normalize(dataset.get("name")),
                "formId": form_id,
                "sourceType": source_type,
                "expectedIds": expected_ids,
                "expectedLabels": label_by_id,
                "linkedIds": linked_ids,
                "renderedIds": rendered_ids,
            }
        )

    de_name_by_id = fetch_data_elements_by_id(api, sorted(all_de_ids))

    rows: list[dict[str, Any]] = []
    owner_summary: list[dict[str, Any]] = []
    status_counts: dict[str, int] = {}

    for owner in owners:
        owner_rows = build_matrix_rows(
            owner_type=owner["ownerType"],
            owner_id=owner["ownerId"],
            owner_name=owner["ownerName"],
            form_id=owner["formId"],
            source_type=owner["sourceType"],
            expected_ids=owner["expectedIds"],
            expected_labels=owner["expectedLabels"],
            linked_ids=owner["linkedIds"],
            rendered_ids=owner["renderedIds"],
            de_name_by_id=de_name_by_id,
        )
        rows.extend(owner_rows)

        local_counts: dict[str, int] = {}
        for row in owner_rows:
            status = row["status"]
            local_counts[status] = local_counts.get(status, 0) + 1
            status_counts[status] = status_counts.get(status, 0) + 1

        owner_summary.append(
            {
                "ownerType": owner["ownerType"],
                "ownerId": owner["ownerId"],
                "ownerName": owner["ownerName"],
                "formId": owner["formId"],
                "sourceType": owner["sourceType"],
                "expectedCount": len(owner["expectedIds"]),
                "linkedCount": len(owner["linkedIds"]),
                "renderedCount": len(owner["renderedIds"]),
                "statusCounts": local_counts,
            }
        )

    report = {
        "timestamp_utc": stamp,
        "instance": api.base,
        "sourceLayoutPayload": str(Path(args.source_layout_payload)),
        "previewDir": str(Path(args.preview_dir)),
        "summary": {
            "owners": len(owners),
            "rows": len(rows),
            "sourceLayoutsLoaded": len(source_layouts),
            "statusCounts": status_counts,
        },
        "owners": owner_summary,
        "rows": rows,
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_csv(csv_path, rows)

    print(f"Wrote JSON: {json_path}")
    print(f"Wrote CSV: {csv_path}")
    print(f"Summary: owners={len(owners)} rows={len(rows)} statusCounts={json.dumps(status_counts, sort_keys=True)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
