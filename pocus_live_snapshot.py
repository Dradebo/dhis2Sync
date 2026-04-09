#!/usr/bin/env python3
"""
Read-only snapshot of key POCUS/POC live metadata surfaces.

Focus:
- Dashboards and dashboard items (to detect "empty dashboards")
- Indicators and program indicators
- Data sets, sections, and dataEntryForm payloads (aggregate custom forms)

Writes a timestamped JSON to docs/seed-extracted/POCUS workbook_xlsx_xml/.
Optionally writes a short Markdown summary.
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
from typing import Any, Dict, List, Optional, Tuple

OUT_DIR = Path("docs/seed-extracted/POCUS workbook_xlsx_xml")


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def _load_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _normalize_base_url(base_url: str) -> str:
    base = base_url.strip().rstrip("/")
    if base.endswith("/api"):
        base = base[: -len("/api")]
    return base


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
        headers = {"Authorization": f"Basic {token}", "Accept": "application/json"}
        return Dhis2(base_url=base, auth_header=headers)

    def get(self, api_path: str, params: Optional[dict] = None, timeout: int = 120) -> Any:
        url = self.base_url + api_path
        if params:
            url += "?" + urllib.parse.urlencode(params, doseq=True)
        req = urllib.request.Request(url, headers=self.auth_header, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.load(resp)


def _contains_prefix(name: str) -> bool:
    upper = (name or "").upper()
    # Intentionally accept either prefix since the live environment has been renamed.
    return "POC" in upper or "POCUS" in upper


def fetch_dashboards(api: Dhis2) -> List[dict]:
    payload = api.get(
        "/api/dashboards",
        {
            "paging": "false",
            "fields": ",".join(
                [
                    "id",
                    "name",
                    "created",
                    "lastUpdated",
                    "publicAccess",
                    "externalAccess",
                    "userGroupAccesses[id,access,userGroup[id,name]]",
                    "userAccesses[id,access,user[id,name]]",
                    "dashboardItems[id,type,visualization[id,name],eventChart[id,name],eventReport[id,name],reportTable[id,name],map[id,name]]",
                ]
            ),
        },
    )
    dashboards = payload.get("dashboards", []) if isinstance(payload, dict) else []
    return [d for d in dashboards if _contains_prefix(d.get("name", ""))]


def dashboard_item_counts(d: dict) -> Dict[str, int]:
    items = d.get("dashboardItems") or []
    counts: Dict[str, int] = {"total": 0}
    for item in items:
        counts["total"] += 1
        t = (item.get("type") or "UNKNOWN").upper()
        counts[t] = counts.get(t, 0) + 1
    return counts


def fetch_indicators(api: Dhis2) -> Tuple[List[dict], List[dict]]:
    ind_payload = api.get(
        "/api/indicators",
        {"paging": "false", "fields": "id,name,shortName,numerator,denominator,indicatorType[id,name],annualized,lastUpdated"},
    )
    pind_payload = api.get(
        "/api/programIndicators",
        {
            "paging": "false",
            "fields": "id,name,shortName,program[id,name],expression,filter,aggregationType,analyticsType,displayInForm,lastUpdated",
        },
    )
    indicators = ind_payload.get("indicators", []) if isinstance(ind_payload, dict) else []
    program_indicators = pind_payload.get("programIndicators", []) if isinstance(pind_payload, dict) else []
    indicators = [x for x in indicators if _contains_prefix(x.get("name", ""))]
    program_indicators = [x for x in program_indicators if _contains_prefix(x.get("name", "")) or _contains_prefix((x.get("program") or {}).get("name", ""))]
    return indicators, program_indicators


def fetch_event_charts(api: Dhis2, ids: List[str]) -> List[dict]:
    out = []
    for cid in sorted({i for i in ids if i}):
        try:
            out.append(
                api.get(
                    "/api/eventCharts/" + cid,
                    {
                        # Pull enough to determine whether the favorite is meaningfully configured.
                        "fields": ",".join(
                            [
                                "id",
                                "name",
                                "type",
                                "displayName",
                                "program[id,name]",
                                "programStage[id,name]",
                                "dataElementDimensions[id,name]",
                                "programIndicatorDimensions[id,name]",
                                "dataDimensionItems[id,name,dimensionItemType]",
                                "trackedEntityAttributeDimensions[id,name]",
                                "categoryDimensions[id,name]",
                                "attributeDimensions[id,name]",
                                "organisationUnits[id,name,level,path]",
                                "organisationUnitLevels[id,level]",
                                "organisationUnitGroups[id,name]",
                                "periodType",
                                "relativePeriods",
                                "startDate",
                                "endDate",
                                "columns[id,name]",
                                "rows[id,name]",
                                "filters[id,name]",
                                "userOrganisationUnit",
                                "userOrganisationUnitChildren",
                                "userOrganisationUnitGrandChildren",
                                "publicAccess",
                                "externalAccess",
                                "userGroupAccesses[id,access,userGroup[id,name]]",
                                "userAccesses[id,access,user[id,name]]",
                                "lastUpdated",
                            ]
                        )
                    },
                )
            )
        except Exception:
            continue
    return out


def fetch_visualizations(api: Dhis2, ids: List[str]) -> List[dict]:
    out = []
    for vid in sorted({i for i in ids if i}):
        try:
            out.append(
                api.get(
                    "/api/visualizations/" + vid,
                    {
                        "fields": ",".join(
                            [
                                "id",
                                "name",
                                "type",
                                "displayName",
                                "columns[id,name]",
                                "rows[id,name]",
                                "filters[id,name]",
                                "dataDimensionItems[id,name,dimensionItemType]",
                                "categoryDimensions[id,name]",
                                "attributeDimensions[id,name]",
                                "organisationUnits[id,name,level,path]",
                                "organisationUnitLevels[id,level]",
                                "organisationUnitGroups[id,name]",
                                "relativePeriods",
                                "startDate",
                                "endDate",
                                "publicAccess",
                                "externalAccess",
                                "userGroupAccesses[id,access,userGroup[id,name]]",
                                "userAccesses[id,access,user[id,name]]",
                                "lastUpdated",
                            ]
                        )
                    },
                )
            )
        except Exception:
            continue
    return out


def fetch_datasets(api: Dhis2) -> List[dict]:
    payload = api.get(
        "/api/dataSets",
        {
            "paging": "false",
            "fields": ",".join(
                [
                    "id",
                    "name",
                    "lastUpdated",
                    "publicAccess",
                    "externalAccess",
                    "userGroupAccesses[id,access,userGroup[id,name]]",
                    "userAccesses[id,access,user[id,name]]",
                    "dataEntryForm[id,name,lastUpdated]",
                    # Sections can act as the primary UX grouping for dataset forms in some configurations.
                    # Some DHIS2 versions also support section-linked forms; include the link when present.
                    "sections[id,name,sortOrder,dataEntryForm[id,name,lastUpdated],dataElements[id,name,formName,shortName,valueType]]",
                    "dataSetElements[dataElement[id,name,formName,shortName,valueType,aggregationType,optionSet[id,name]]]",
                ]
            ),
        },
    )
    data_sets = payload.get("dataSets", []) if isinstance(payload, dict) else []
    return [ds for ds in data_sets if _contains_prefix(ds.get("name", ""))]


def fetch_data_entry_form_html(api: Dhis2, form_id: str) -> Optional[dict]:
    # Pull full htmlCode only on demand to keep the main snapshot smaller.
    try:
        return api.get("/api/dataEntryForms/" + form_id, {"fields": "id,name,htmlCode,lastUpdated,lastUpdatedBy[id,name]"})
    except Exception:
        return None


def fetch_programs(api: Dhis2) -> List[dict]:
    payload = api.get(
        "/api/programs",
        {
            "paging": "false",
            "fields": ",".join(
                [
                    "id",
                    "name",
                    "programType",
                    "lastUpdated",
                    "publicAccess",
                    "externalAccess",
                    "userGroupAccesses[id,access,userGroup[id,name]]",
                    "userAccesses[id,access,user[id,name]]",
                    "programStages[id,name,repeatable,sortOrder,lastUpdated,dataEntryForm[id,name,lastUpdated],programStageSections[id,name,sortOrder]]",
                ]
            ),
        },
    )
    programs = payload.get("programs", []) if isinstance(payload, dict) else []
    return [p for p in programs if _contains_prefix(p.get("name", ""))]


def build_snapshot(api: Dhis2, include_form_html: bool, include_dashboard_item_defs: bool) -> dict:
    dashboards = fetch_dashboards(api)
    indicators, program_indicators = fetch_indicators(api)
    programs = fetch_programs(api)
    data_sets = fetch_datasets(api)

    event_chart_ids = []
    visualization_ids = []
    if include_dashboard_item_defs:
        for d in dashboards:
            for item in d.get("dashboardItems") or []:
                ec = (item.get("eventChart") or {}).get("id")
                viz = (item.get("visualization") or {}).get("id")
                if ec:
                    event_chart_ids.append(ec)
                if viz:
                    visualization_ids.append(viz)

    event_charts = fetch_event_charts(api, event_chart_ids) if include_dashboard_item_defs else []
    visualizations = fetch_visualizations(api, visualization_ids) if include_dashboard_item_defs else []

    empty_dashboards = []
    dash_summaries = []
    for d in dashboards:
        counts = dashboard_item_counts(d)
        dash_summaries.append({"id": d.get("id"), "name": d.get("name"), "counts": counts, "lastUpdated": d.get("lastUpdated")})
        if counts.get("total", 0) == 0:
            empty_dashboards.append({"id": d.get("id"), "name": d.get("name")})

    # Aggregate custom forms are typically on datasets.
    forms: Dict[str, dict] = {}
    if include_form_html:
        # Dataset-level forms.
        for ds in data_sets:
            form = ds.get("dataEntryForm") or {}
            form_id = form.get("id")
            if not form_id:
                # If dataset doesn't have a dataset-level form, sections may (depending on DHIS2 version/config).
                for section in ds.get("sections") or []:
                    sf = section.get("dataEntryForm") or {}
                    sf_id = sf.get("id")
                    if not sf_id or sf_id in forms:
                        continue
                    full = fetch_data_entry_form_html(api, sf_id)
                    if full:
                        forms[sf_id] = full
                continue
            full = fetch_data_entry_form_html(api, form_id)
            if full:
                forms[form_id] = full
        # Program stage forms.
        for program in programs:
            for stage in program.get("programStages") or []:
                sf = stage.get("dataEntryForm") or {}
                sf_id = sf.get("id")
                if not sf_id or sf_id in forms:
                    continue
                full = fetch_data_entry_form_html(api, sf_id)
                if full:
                    forms[sf_id] = full

    return {
        "timestampUtc": _utc_stamp(),
        "instance": api.base_url,
        "dashboards": dashboards,
        "dashboardSummary": {"count": len(dashboards), "empty": empty_dashboards, "byDashboard": dash_summaries},
        "dashboardItemDefs": {
            "eventCharts": event_charts,
            "visualizations": visualizations,
        }
        if include_dashboard_item_defs
        else {},
        "indicators": {"classic": indicators, "program": program_indicators},
        "programs": programs,
        "dataSets": data_sets,
        "dataEntryForms": forms,
    }


def write_outputs(snapshot: dict, write_md: bool) -> Dict[str, str]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = snapshot["timestampUtc"]
    json_path = OUT_DIR / f"pocus_live_snapshot_{stamp}.json"
    json_path.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    out = {"json": str(json_path)}
    if write_md:
        md_path = OUT_DIR / f"pocus_live_snapshot_{stamp}.md"
        summary = snapshot.get("dashboardSummary") or {}
        empty = summary.get("empty") or []
        lines = []
        lines.append("# POCUS Live Snapshot")
        lines.append("")
        lines.append(f"- timestampUtc: `{stamp}`")
        lines.append(f"- instance: `{snapshot.get('instance')}`")
        lines.append(f"- dashboards (POC/POCUS): `{summary.get('count', 0)}`")
        lines.append(f"- empty dashboards: `{len(empty)}`")
        for d in empty:
            lines.append(f"  - `{d.get('name')}` `{d.get('id')}`")
        lines.append("")
        lines.append(f"- classic indicators (POC/POCUS): `{len((snapshot.get('indicators') or {}).get('classic') or [])}`")
        lines.append(f"- program indicators (POC/POCUS/program): `{len((snapshot.get('indicators') or {}).get('program') or [])}`")
        lines.append(f"- datasets (POC/POCUS): `{len(snapshot.get('dataSets') or [])}`")
        md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        out["md"] = str(md_path)
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--include-form-html", action="store_true", help="Fetch full dataEntryForm htmlCode bodies for linked dataset forms.")
    parser.add_argument(
        "--include-dashboard-item-defs",
        action="store_true",
        help="Fetch full definitions for referenced eventCharts and visualizations in the POC/POCUS dashboards.",
    )
    parser.add_argument("--md", action="store_true", help="Also write a short Markdown summary.")
    args = parser.parse_args()

    api = Dhis2.from_config(args.config)
    snapshot = build_snapshot(
        api,
        include_form_html=bool(args.include_form_html),
        include_dashboard_item_defs=bool(args.include_dashboard_item_defs),
    )
    out = write_outputs(snapshot, write_md=bool(args.md))
    sys.stdout.write(json.dumps(out, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
