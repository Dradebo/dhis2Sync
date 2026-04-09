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
USER_ID = "s46BZ8oU923"
USERNAME = "sean.atibuni@gmail.com"

TRACKER_PROGRAM_ID = "l2ID8Y8XC3M"
TRACKER_TEST_STAGE_ID = "PKSwRZ8G4B6"
TRACKER_OSCE_STAGE_ID = "ZqHWdbIE9f5"
IPDCF_PROGRAM_ID = "sRT2req8SUi"
IPDCF_STAGE_ID = "tT75nSXNpoz"
QPS_PROGRAM_ID = "fkKwvjpL9lL"
QPS_STAGE_ID = "u8uTN2UL2cC"
QMWS_PROGRAM_ID = "qd0vN0vV8G1"
QMWS_STAGE_ID = "x1b6OtRwhHp"


@dataclass(frozen=True)
class EventChartDef:
    dashboard: str
    title: str
    program_id: str
    stage_id: str
    indicator_id: str


@dataclass(frozen=True)
class VisualizationDef:
    dashboard: str
    title: str
    indicator_id: str


DASHBOARD_ORDER = [
    "POC - Training Outcomes",
    "POC - Clinical Record Review",
    "POC - Survey Findings",
    "POC - Facility Logbook Review",
]


EVENT_CHART_DEFS: list[EventChartDef] = [
    EventChartDef("POC - Training Outcomes", "Pre-test submissions", TRACKER_PROGRAM_ID, TRACKER_TEST_STAGE_ID, "RylWgYo6hMd"),
    EventChartDef("POC - Training Outcomes", "Pre-test mean score", TRACKER_PROGRAM_ID, TRACKER_TEST_STAGE_ID, "XsoTnbV7ZkL"),
    EventChartDef("POC - Training Outcomes", "Pre-test score percentage", TRACKER_PROGRAM_ID, TRACKER_TEST_STAGE_ID, "EzVaz4JrMTd"),
    EventChartDef("POC - Training Outcomes", "Post-test submissions", TRACKER_PROGRAM_ID, TRACKER_TEST_STAGE_ID, "eFaQSjgPAqG"),
    EventChartDef("POC - Training Outcomes", "Post-test mean score", TRACKER_PROGRAM_ID, TRACKER_TEST_STAGE_ID, "w7E0US5SSBM"),
    EventChartDef("POC - Training Outcomes", "Post-test score percentage", TRACKER_PROGRAM_ID, TRACKER_TEST_STAGE_ID, "Faepk24k5oz"),
    EventChartDef("POC - Training Outcomes", "OSCE evaluation count", TRACKER_PROGRAM_ID, TRACKER_OSCE_STAGE_ID, "MvqD37wwf64"),
    EventChartDef("POC - Training Outcomes", "OSCE mean score", TRACKER_PROGRAM_ID, TRACKER_OSCE_STAGE_ID, "hzjIJjzih0w"),
    EventChartDef("POC - Training Outcomes", "OSCE score percentage", TRACKER_PROGRAM_ID, TRACKER_OSCE_STAGE_ID, "vMPEk6zlD1Z"),
    EventChartDef("POC - Training Outcomes", "OSCE pass rate", TRACKER_PROGRAM_ID, TRACKER_OSCE_STAGE_ID, "qxinQdimDYM"),
    EventChartDef("POC - Clinical Record Review", "Reviewed records", IPDCF_PROGRAM_ID, IPDCF_STAGE_ID, "wjdV3oZS5Nn"),
    EventChartDef("POC - Clinical Record Review", "Records with ultrasound use", IPDCF_PROGRAM_ID, IPDCF_STAGE_ID, "v40WzxId3Qy"),
    EventChartDef("POC - Clinical Record Review", "Mean scans per reviewed record", IPDCF_PROGRAM_ID, IPDCF_STAGE_ID, "e0O2uoNxSUt"),
    EventChartDef("POC - Clinical Record Review", "Mean prenatal visits", IPDCF_PROGRAM_ID, IPDCF_STAGE_ID, "ZmW3f6SGCHD"),
    EventChartDef("POC - Clinical Record Review", "Mean previous pregnancies", IPDCF_PROGRAM_ID, IPDCF_STAGE_ID, "Ru3K1c0pj8J"),
    EventChartDef("POC - Clinical Record Review", "Mean previous cesareans", IPDCF_PROGRAM_ID, IPDCF_STAGE_ID, "qcdwtUfzDDW"),
    EventChartDef("POC - Clinical Record Review", "Records with pregnancy-related ultrasound received", IPDCF_PROGRAM_ID, IPDCF_STAGE_ID, "EpTfHeelQ29"),
    EventChartDef("POC - Clinical Record Review", "Gestational diabetes in most recent pregnancy", IPDCF_PROGRAM_ID, IPDCF_STAGE_ID, "onYCCUJGqZk"),
    EventChartDef("POC - Clinical Record Review", "Placenta previa in most recent pregnancy", IPDCF_PROGRAM_ID, IPDCF_STAGE_ID, "RZUNH5eoh5J"),
    EventChartDef("POC - Clinical Record Review", "Planned cesarean deliveries", IPDCF_PROGRAM_ID, IPDCF_STAGE_ID, "AoWAitAsA2F"),
    EventChartDef("POC - Clinical Record Review", "Emergent cesarean deliveries", IPDCF_PROGRAM_ID, IPDCF_STAGE_ID, "ZLtQr6b4anV"),
    EventChartDef("POC - Survey Findings", "Patient response volume", QPS_PROGRAM_ID, QPS_STAGE_ID, "L1xpAEZOQx5"),
    EventChartDef("POC - Survey Findings", "Procedure explained before scan", QPS_PROGRAM_ID, QPS_STAGE_ID, "Mwk6i2crYuG"),
    EventChartDef("POC - Survey Findings", "Very satisfied with ultrasound today", QPS_PROGRAM_ID, QPS_STAGE_ID, "ZT9jFYvpPJR"),
    EventChartDef("POC - Survey Findings", "Very satisfied with care today", QPS_PROGRAM_ID, QPS_STAGE_ID, "BA88rU1NTKb"),
    EventChartDef("POC - Survey Findings", "Would return for future ultrasound", QPS_PROGRAM_ID, QPS_STAGE_ID, "GldLJ1mrzHg"),
    EventChartDef("POC - Survey Findings", "Recommend ultrasound likely", QPS_PROGRAM_ID, QPS_STAGE_ID, "I9RPKiZhBoC"),
    EventChartDef("POC - Survey Findings", "Midwife response volume", QMWS_PROGRAM_ID, QMWS_STAGE_ID, "a8MC3iX2bH6"),
    EventChartDef("POC - Survey Findings", "Current use never", QMWS_PROGRAM_ID, QMWS_STAGE_ID, "LrQPtY0B1Kj"),
    EventChartDef("POC - Survey Findings", "Overall opinion positive", QMWS_PROGRAM_ID, QMWS_STAGE_ID, "wwngnDidNU1"),
    EventChartDef("POC - Survey Findings", "Recommend POC very likely", QMWS_PROGRAM_ID, QMWS_STAGE_ID, "vgEm9JDy1P5"),
]


VISUALIZATION_DEFS: list[VisualizationDef] = [
    VisualizationDef("POC - Facility Logbook Review", "Referral rate", "jO1WvmlJxxB"),
    VisualizationDef("POC - Facility Logbook Review", "Hospital referral share", "UuYbbtdv5ps"),
    VisualizationDef("POC - Facility Logbook Review", "Specialist referral share", "KaXk9DPApZK"),
    VisualizationDef("POC - Facility Logbook Review", "Additional imaging referral share", "fH9w1bBIHNI"),
    VisualizationDef("POC - Facility Logbook Review", "Planned cesarean rate per scan", "YtVcK2k2q7L"),
    VisualizationDef("POC - Facility Logbook Review", "Emergent cesarean rate per scan", "DcO3RLKsqqd"),
    VisualizationDef("POC - Facility Logbook Review", "Fetal distress share among emergent cesareans", "BmrkgIDBId2"),
    VisualizationDef("POC - Facility Logbook Review", "Preterm vaginal share", "qKNCDBCXvzy"),
]


PRIVATE_SHARING = {
    "publicAccess": "--------",
    "externalAccess": False,
    "userGroupAccesses": [],
    "userAccesses": [],
}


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

    def set_private_sharing(self, object_type: str, object_id: str) -> tuple[int, Any]:
        payload = {
            "object": {
                "publicAccess": "--------",
                "externalAccess": False,
                "userGroupAccesses": [],
                "userAccesses": [],
            }
        }
        return self.post(f"sharing?type={object_type}&id={object_id}", payload)


def normalize(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def layout_items(refs: list[dict[str, str]], key: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for index, ref in enumerate(refs):
        items.append(
            {
                "x": (index % 4) * 12,
                "y": (index // 4) * 8,
                "width": 12,
                "height": 8,
                key: {"id": ref["id"]},
            }
        )
    return items


def make_event_chart(chart_id: str, item: EventChartDef) -> dict[str, Any]:
    return {
        "id": chart_id,
        "name": f"{item.dashboard} - {item.title}",
        "type": "SINGLE_VALUE",
        "program": {"id": item.program_id},
        "programStage": {"id": item.stage_id},
        "value": {"id": item.indicator_id},
        "eventStatus": "COMPLETED",
        "completedOnly": False,
        "userOrganisationUnit": True,
        "userOrganisationUnitChildren": False,
        "userOrganisationUnitGrandChildren": False,
        "hideTitle": True,
        "showData": True,
        "showDimensionLabels": False,
        "hideLegend": False,
        "hideEmptyRows": False,
        "noSpaceBetweenColumns": False,
        "digitGroupSeparator": "SPACE",
        "relativePeriods": {"last12Months": True},
        **PRIVATE_SHARING,
    }


def make_visualization(vis_id: str, item: VisualizationDef) -> dict[str, Any]:
    return {
        "id": vis_id,
        "name": f"{item.dashboard} - {item.title}",
        "type": "SINGLE_VALUE",
        "aggregationType": "DEFAULT",
        "dataDimensionItems": [{"indicator": {"id": item.indicator_id}, "dataDimensionItemType": "INDICATOR"}],
        "relativePeriods": {"last12Months": True},
        "userOrganisationUnit": True,
        "userOrganisationUnitChildren": False,
        "userOrganisationUnitGrandChildren": False,
        "completedOnly": False,
        "hideTitle": True,
        "showData": True,
        "showDimensionLabels": False,
        "hideLegend": False,
        "hideEmptyRows": False,
        "hideEmptyColumns": False,
        "digitGroupSeparator": "SPACE",
        "filters": [{"id": "ou"}, {"id": "pe"}],
        "columns": [{"id": "dx"}],
        "rows": [],
        **PRIVATE_SHARING,
    }


def collect_existing_names(api: Api, endpoint: str) -> set[str]:
    status, payload = api.get(f"{endpoint}.json?paging=false&fields=id,name")
    if status != 200:
        raise SystemExit(f"Failed to list {endpoint}: HTTP {status}")
    key = endpoint
    rows = payload.get(key) or []
    return {normalize(row.get("name")) for row in rows if isinstance(row, dict)}


def generated_ids(api: Api, count: int) -> list[str]:
    status, payload = api.get(f"system/id.json?limit={count}")
    if status != 200:
        raise SystemExit(f"Failed to generate ids: HTTP {status}")
    return payload.get("codes") or []


def fetch_readback(api: Api, path: str) -> Any:
    status, payload = api.get(path)
    if status != 200:
        raise SystemExit(f"Readback failed for {path}: HTTP {status}")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Build initial private POCUS dashboards and analytics objects.")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    base_url = os.getenv("QA_DHIS2_URL", config.get("base_url", "")).strip()
    username = os.getenv("QA_DHIS2_USERNAME", config.get("username", "")).strip()
    password = os.getenv("QA_DHIS2_PASSWORD", config.get("password", "")).strip()
    if not base_url or not username or not password:
        raise SystemExit("Missing DHIS2 credentials")
    if username != USERNAME:
        raise SystemExit(f"Configured username {username} does not match expected private owner {USERNAME}")

    api = Api(base_url, username, password)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")

    event_chart_names = {f"{item.dashboard} - {item.title}" for item in EVENT_CHART_DEFS}
    visualization_names = {f"{item.dashboard} - {item.title}" for item in VISUALIZATION_DEFS}
    dashboard_names = set(DASHBOARD_ORDER)

    existing_event_charts = collect_existing_names(api, "eventCharts")
    existing_visualizations = collect_existing_names(api, "visualizations")
    existing_dashboards = collect_existing_names(api, "dashboards")

    collisions = sorted(
        (event_chart_names & existing_event_charts)
        | (visualization_names & existing_visualizations)
        | (dashboard_names & existing_dashboards)
    )
    if collisions:
        raise SystemExit(f"Aborting to avoid duplicates. Existing objects already use these names: {collisions}")

    ids = generated_ids(api, len(EVENT_CHART_DEFS) + len(VISUALIZATION_DEFS) + len(DASHBOARD_ORDER))
    if len(ids) != len(EVENT_CHART_DEFS) + len(VISUALIZATION_DEFS) + len(DASHBOARD_ORDER):
        raise SystemExit("Failed to allocate enough DHIS2 ids")

    event_chart_ids = ids[: len(EVENT_CHART_DEFS)]
    visualization_ids = ids[len(EVENT_CHART_DEFS) : len(EVENT_CHART_DEFS) + len(VISUALIZATION_DEFS)]
    dashboard_ids = ids[len(EVENT_CHART_DEFS) + len(VISUALIZATION_DEFS) :]

    event_charts = [make_event_chart(chart_id, item) for chart_id, item in zip(event_chart_ids, EVENT_CHART_DEFS)]
    visualizations = [make_visualization(vis_id, item) for vis_id, item in zip(visualization_ids, VISUALIZATION_DEFS)]

    dashboard_item_maps: dict[str, list[dict[str, str]]] = {name: [] for name in DASHBOARD_ORDER}
    for chart in event_charts:
        dashboard_name = normalize(chart["name"]).rsplit(" - ", 1)[0]
        dashboard_item_maps[dashboard_name].append({"id": chart["id"]})
    for vis in visualizations:
        dashboard_name = normalize(vis["name"]).rsplit(" - ", 1)[0]
        dashboard_item_maps[dashboard_name].append({"id": vis["id"]})

    dashboards: list[dict[str, Any]] = []
    for dash_id, dash_name in zip(dashboard_ids, DASHBOARD_ORDER):
        refs = dashboard_item_maps[dash_name]
        key = "eventChart" if dash_name != "POC - Facility Logbook Review" else "visualization"
        dashboards.append(
            {
                "id": dash_id,
                "name": dash_name,
                "dashboardItems": layout_items(refs, key),
                **PRIVATE_SHARING,
            }
        )

    payload = {"eventCharts": event_charts, "visualizations": visualizations, "dashboards": dashboards}

    plan_artifact = OUTPUT_DIR / f"pocus_dashboard_build_plan_{stamp}.json"
    plan_artifact.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote plan artifact: {plan_artifact}")

    if not args.apply:
        note_artifact = OUTPUT_DIR / f"pocus_dashboard_build_note_{stamp}.json"
        note_artifact.write_text(
            json.dumps(
                {
                    "message": (
                        "Metadata dry-run is intentionally disabled for this script because "
                        "the current DHIS2 instance did not reliably honor dryRun=true during testing."
                    )
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        print(f"Wrote note artifact: {note_artifact}")
        return 0

    status, report = api.post("metadata?importStrategy=CREATE", payload)
    apply_artifact = OUTPUT_DIR / f"pocus_dashboard_build_apply_{stamp}.json"
    apply_artifact.write_text(json.dumps({"status": status, "report": report}, indent=2), encoding="utf-8")
    print(f"Wrote apply artifact: {apply_artifact}")
    if status != 200:
        raise SystemExit(f"Import failed: HTTP {status}")

    sharing_results: dict[str, list[dict[str, Any]]] = {"dashboards": [], "eventCharts": [], "visualizations": []}
    for object_type, object_ids in [
        ("dashboard", dashboard_ids),
        ("eventChart", event_chart_ids),
        ("visualization", visualization_ids),
    ]:
        target_key = f"{object_type}s" if object_type != "dashboard" else "dashboards"
        for object_id in object_ids:
            share_status, share_report = api.set_private_sharing(object_type, object_id)
            sharing_results[target_key].append({"id": object_id, "status": share_status, "report": share_report})
            if share_status != 200:
                raise SystemExit(f"Sharing update failed for {object_type} {object_id}: HTTP {share_status}")

    readback = {
        "eventCharts": fetch_readback(
            api,
            f"eventCharts.json?paging=false&filter=id:in:[{','.join(event_chart_ids)}]"
            "&fields=id,name,type,program[id,name],programStage[id,name],value[id],sharing,user[id,username]",
        ),
        "visualizations": fetch_readback(
            api,
            f"visualizations.json?paging=false&filter=id:in:[{','.join(visualization_ids)}]"
            "&fields=id,name,type,sharing,user[id,username],dataDimensionItems[indicator[id],dataDimensionItemType]",
        ),
        "dashboards": fetch_readback(
            api,
            f"dashboards.json?paging=false&filter=id:in:[{','.join(dashboard_ids)}]"
            "&fields=id,name,sharing,user[id,username],dashboardItems[id,x,y,width,height,visualization[id,name],eventChart[id,name]]",
        ),
        "sharingResults": sharing_results,
    }
    readback_artifact = OUTPUT_DIR / f"pocus_dashboard_build_readback_{stamp}.json"
    readback_artifact.write_text(json.dumps(readback, indent=2), encoding="utf-8")
    print(f"Wrote readback artifact: {readback_artifact}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
