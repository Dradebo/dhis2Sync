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
TRACKER_PROGRAM_ID = "l2ID8Y8XC3M"
TRACKER_TET_ID = "BZOAyUmkoue"
TRAINING_DASHBOARD_NAME = "POC - Training Outcomes"
PRIVATE_USER_ID = "s46BZ8oU923"

PRE_TEST_SELECTOR_DE = "EdIWABOG6de"
PRE_TEST_SELECTOR_CODE = "Pre-test"
POST_TEST_SELECTOR_CODE = "Post test"

PRE_QUESTIONS = [
    ("AHuMaKKhez8", "1"),
    ("QmNzObupIn1", "1"),
    ("uqKtqWs55rj", "3"),
    ("Yu8CodahFMn", "2"),
    ("gXm3hAhJuL1", "2"),
    ("G203pdKy1Hq", "1"),
    ("GcxBUorY0ju", "3"),
    ("dUt8rh8V7YP", "1"),
    ("yTVOlcI4j7J", "1"),
    ("Ga2AQNKz3Wy", "5"),
]

POST_QUESTIONS = [
    ("UgVFVyDJcKk", "1"),
    ("vDdzgEPBzt0", "1"),
    ("kQpda0s7ZBW", "3"),
    ("GnsHwu4wnXq", "2"),
    ("ypYu1g25aZF", "2"),
    ("CK0EHBbMaX1", "1"),
    ("wOdsKuJXsSd", "3"),
    ("kVsC2ou7Ujg", "1"),
    ("gcAwhuAbYqa", "1"),
    ("CBOEKMU0KvX", "5"),
]

TEAS = [
    {
        "name": "POC - Tracker - Latest pre-test total score",
        "shortName": "POC Trk pre score",
        "valueType": "INTEGER_ZERO_OR_POSITIVE",
        "aggregationType": "AVERAGE",
    },
    {
        "name": "POC - Tracker - Latest post-test total score",
        "shortName": "POC Trk post score",
        "valueType": "INTEGER_ZERO_OR_POSITIVE",
        "aggregationType": "AVERAGE",
    },
    {
        "name": "POC - Tracker - Score improvement",
        "shortName": "POC Trk improve",
        "valueType": "INTEGER",
        "aggregationType": "AVERAGE",
    },
]

PROGRAM_INDICATORS = [
    {
        "name": "POC - Tracker - Mean score improvement",
        "shortName": "POC Trk mean improve",
        "code": "POC_TRACKER_MEAN_SCORE_IMPROVEMENT",
        "analyticsType": "ENROLLMENT",
        "aggregationType": "AVERAGE",
    },
    {
        "name": "POC - Tracker - Trainees with score improvement",
        "shortName": "POC Trk improved share",
        "code": "POC_TRACKER_SCORE_IMPROVEMENT_SHARE",
        "analyticsType": "ENROLLMENT",
        "aggregationType": "AVERAGE",
    },
]

VISUALIZATIONS = [
    "POC - Training Outcomes - Mean score improvement",
    "POC - Training Outcomes - Trainees with score improvement",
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
        encoded_path = urllib.parse.quote(path.lstrip("/"), safe="/?&=,:[]")
        url = f"{self.base}/api/{encoded_path}"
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

    def delete(self, path: str) -> tuple[int, Any]:
        return self.request("DELETE", path)

    def set_private_sharing(self, object_type: str, object_id: str) -> tuple[int, Any]:
        return self.post(f"sharing?type={object_type}&id={object_id}", {"object": dict(PRIVATE_SHARING)})


def normalize(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def fetch_or_fail(api: Api, path: str) -> Any:
    status, payload = api.get(path)
    if status != 200:
        raise SystemExit(f"GET failed for {path}: HTTP {status}")
    return payload


def first_by_name(rows: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    for row in rows:
        if normalize(row.get("name")) == name:
            return row
    return None


def build_score_expression(pairs: list[tuple[str, str]]) -> str:
    return " + ".join([f"if(#{{PKSwRZ8G4B6.{de_id}}} == '{answer}',1,0)" for de_id, answer in pairs])


def compute_score(data_values: dict[str, str], pairs: list[tuple[str, str]]) -> int:
    return sum(1 for de_id, answer in pairs if normalize(data_values.get(de_id)) == answer)


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Add tracker pre/post score summary model and improvement analytics.")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    base_url = os.getenv("QA_DHIS2_URL", config.get("base_url", "")).strip()
    username = os.getenv("QA_DHIS2_USERNAME", config.get("username", "")).strip()
    password = os.getenv("QA_DHIS2_PASSWORD", config.get("password", "")).strip()
    if not base_url or not username or not password:
        raise SystemExit("Missing DHIS2 credentials")

    api = Api(base_url, username, password)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")

    backup = {
        "program": fetch_or_fail(
            api,
            f"programs/{TRACKER_PROGRAM_ID}.json?fields=id,name,trackedEntityType[id,name],programTrackedEntityAttributes[id,mandatory,searchable,trackedEntityAttribute[id,name,shortName,valueType]],programIndicators[id,name,code,analyticsType,aggregationType,expression,filter]",
        ),
        "trackedEntityType": fetch_or_fail(
            api,
            f"trackedEntityTypes/{TRACKER_TET_ID}.json?fields=id,name,trackedEntityTypeAttributes[id,mandatory,searchable,trackedEntityAttribute[id,name,shortName,valueType]]",
        ),
        "trackedEntityAttributes": fetch_or_fail(
            api,
            "trackedEntityAttributes.json?paging=false&fields=id,name,shortName,valueType,aggregationType&filter=name:ilike:POC - Tracker -",
        ),
        "programIndicators": fetch_or_fail(
            api,
            f"programIndicators.json?paging=false&fields=id,name,shortName,code,analyticsType,aggregationType,expression,filter&filter=program.id:eq:{TRACKER_PROGRAM_ID}",
        ),
        "trainingDashboard": fetch_or_fail(
            api,
            "dashboards.json?paging=false&fields=id,name,sharing,user[id,username],dashboardItems[id,x,y,width,height,visualization[id,name],eventChart[id,name]]&filter=name:eq:POC - Training Outcomes",
        ),
        "visualizations": fetch_or_fail(
            api,
            "visualizations.json?paging=false&fields=id,name,sharing,user[id,username],dataDimensionItems[dataDimensionItemType,programIndicator[id],indicator[id]]&filter=name:ilike:POC - Training Outcomes -",
        ),
    }
    backup_path = OUTPUT_DIR / f"tracker_prepost_model_backup_{stamp}.json"
    write_json(backup_path, backup)
    print(f"Wrote backup: {backup_path}")

    existing_teas = backup["trackedEntityAttributes"].get("trackedEntityAttributes") or []
    existing_pis = backup["programIndicators"].get("programIndicators") or []
    existing_visualizations = backup["visualizations"].get("visualizations") or []
    dashboard_rows = backup["trainingDashboard"].get("dashboards") or []
    if not dashboard_rows:
        raise SystemExit("Training dashboard not found")
    training_dashboard = dashboard_rows[0]

    if first_by_name(existing_visualizations, "POCUS - TEMP - Program indicator visualization pilot"):
        temp_row = first_by_name(existing_visualizations, "POCUS - TEMP - Program indicator visualization pilot")
        if temp_row:
            api.delete(f"visualizations/{temp_row['id']}")

    tea_ids: dict[str, str] = {}
    new_teas = []
    for tea in TEAS:
        row = first_by_name(existing_teas, tea["name"])
        if row:
            tea_ids[tea["name"]] = row["id"]
        else:
            new_teas.append({**tea, "publicAccess": "--------"})

    if new_teas and not args.apply:
        plan_path = OUTPUT_DIR / f"tracker_prepost_model_plan_{stamp}.json"
        write_json(plan_path, {"trackedEntityAttributes": new_teas})
        print(f"Wrote plan: {plan_path}")
        return 0

    if new_teas:
        status, report = api.post("metadata?importStrategy=CREATE", {"trackedEntityAttributes": new_teas})
        create_path = OUTPUT_DIR / f"tracker_prepost_model_teas_create_{stamp}.json"
        write_json(create_path, {"status": status, "report": report})
        print(f"Wrote TEA create artifact: {create_path}")
        if status != 200:
            raise SystemExit(f"TEA create failed: HTTP {status}")
        fresh_teas = fetch_or_fail(api, "trackedEntityAttributes.json?paging=false&fields=id,name&filter=name:ilike:POC - Tracker -")
        for tea in fresh_teas.get("trackedEntityAttributes") or []:
            tea_ids[tea["name"]] = tea["id"]

    tet = backup["trackedEntityType"]
    teta_existing = {normalize((row.get("trackedEntityAttribute") or {}).get("id")) for row in tet.get("trackedEntityTypeAttributes") or []}
    new_tetas = []
    for tea in TEAS:
        tea_id = tea_ids[tea["name"]]
        if tea_id not in teta_existing:
            new_tetas.append(
                {
                    "trackedEntityType": {"id": TRACKER_TET_ID},
                    "trackedEntityAttribute": {"id": tea_id},
                    "mandatory": False,
                    "searchable": False,
                }
            )

    program = backup["program"]
    ptea_existing = {normalize((row.get("trackedEntityAttribute") or {}).get("id")) for row in program.get("programTrackedEntityAttributes") or []}
    new_pteas = []
    for tea in TEAS:
        tea_id = tea_ids[tea["name"]]
        if tea_id not in ptea_existing:
            new_pteas.append(
                {
                    "program": {"id": TRACKER_PROGRAM_ID},
                    "trackedEntityAttribute": {"id": tea_id},
                    "mandatory": False,
                    "searchable": False,
                }
            )

    if new_tetas or new_pteas:
        status, report = api.post(
            "metadata?importStrategy=CREATE",
            {
                **({"trackedEntityTypeAttributes": new_tetas} if new_tetas else {}),
                **({"programTrackedEntityAttributes": new_pteas} if new_pteas else {}),
            },
        )
        assoc_path = OUTPUT_DIR / f"tracker_prepost_model_associations_{stamp}.json"
        write_json(assoc_path, {"status": status, "report": report})
        print(f"Wrote association artifact: {assoc_path}")
        if status != 200:
            raise SystemExit(f"Association create failed: HTTP {status}")

    pre_tea = tea_ids["POC - Tracker - Latest pre-test total score"]
    post_tea = tea_ids["POC - Tracker - Latest post-test total score"]
    improvement_tea = tea_ids["POC - Tracker - Score improvement"]

    new_program_indicators = []
    if not first_by_name(existing_pis, "POC - Tracker - Mean score improvement"):
        new_program_indicators.append(
            {
                "name": "POC - Tracker - Mean score improvement",
                "shortName": "POC Trk mean improve",
                "code": "POC_TRACKER_MEAN_SCORE_IMPROVEMENT",
                "program": {"id": TRACKER_PROGRAM_ID},
                "analyticsType": "ENROLLMENT",
                "aggregationType": "AVERAGE",
                "expression": f"A{{{improvement_tea}}}",
                "filter": f"d2:hasValue(A{{{improvement_tea}}})",
            }
        )
    if not first_by_name(existing_pis, "POC - Tracker - Trainees with score improvement"):
        new_program_indicators.append(
            {
                "name": "POC - Tracker - Trainees with score improvement",
                "shortName": "POC Trk improved share",
                "code": "POC_TRACKER_SCORE_IMPROVEMENT_SHARE",
                "program": {"id": TRACKER_PROGRAM_ID},
                "analyticsType": "ENROLLMENT",
                "aggregationType": "AVERAGE",
                "expression": f"if(A{{{improvement_tea}}} > 0,100,0)",
                "filter": f"d2:hasValue(A{{{improvement_tea}}})",
            }
        )

    if new_program_indicators:
        status, report = api.post("metadata?importStrategy=CREATE", {"programIndicators": new_program_indicators})
        pi_path = OUTPUT_DIR / f"tracker_prepost_model_program_indicators_{stamp}.json"
        write_json(pi_path, {"status": status, "report": report})
        print(f"Wrote program indicator artifact: {pi_path}")
        if status != 200:
            raise SystemExit(f"Program indicator create failed: HTTP {status}")
        existing_pis = fetch_or_fail(
            api,
            f"programIndicators.json?paging=false&fields=id,name,code,analyticsType,aggregationType,expression,filter&filter=program.id:eq:{TRACKER_PROGRAM_ID}",
        ).get("programIndicators") or []

    pi_ids = {
        "mean": first_by_name(existing_pis, "POC - Tracker - Mean score improvement")["id"],
        "share": first_by_name(existing_pis, "POC - Tracker - Trainees with score improvement")["id"],
    }

    new_visualizations = []
    if not first_by_name(existing_visualizations, "POC - Training Outcomes - Mean score improvement"):
        new_visualizations.append(
            {
                "name": "POC - Training Outcomes - Mean score improvement",
                "type": "SINGLE_VALUE",
                "dataDimensionItems": [{"programIndicator": {"id": pi_ids["mean"]}, "dataDimensionItemType": "PROGRAM_INDICATOR"}],
                "relativePeriods": {"last12Months": True},
                "userOrganisationUnit": True,
                "userOrganisationUnitChildren": False,
                "userOrganisationUnitGrandChildren": False,
                "hideTitle": True,
                "showData": True,
                "hideEmptyRows": False,
                "hideEmptyColumns": False,
                "digitGroupSeparator": "SPACE",
                "filters": [{"id": "ou"}, {"id": "pe"}],
                "columns": [{"id": "dx"}],
                "rows": [],
                **PRIVATE_SHARING,
            }
        )
    if not first_by_name(existing_visualizations, "POC - Training Outcomes - Trainees with score improvement"):
        new_visualizations.append(
            {
                "name": "POC - Training Outcomes - Trainees with score improvement",
                "type": "SINGLE_VALUE",
                "dataDimensionItems": [{"programIndicator": {"id": pi_ids["share"]}, "dataDimensionItemType": "PROGRAM_INDICATOR"}],
                "relativePeriods": {"last12Months": True},
                "userOrganisationUnit": True,
                "userOrganisationUnitChildren": False,
                "userOrganisationUnitGrandChildren": False,
                "hideTitle": True,
                "showData": True,
                "hideEmptyRows": False,
                "hideEmptyColumns": False,
                "digitGroupSeparator": "SPACE",
                "filters": [{"id": "ou"}, {"id": "pe"}],
                "columns": [{"id": "dx"}],
                "rows": [],
                **PRIVATE_SHARING,
            }
        )

    if new_visualizations:
        status, report = api.post("metadata?importStrategy=CREATE", {"visualizations": new_visualizations})
        vis_path = OUTPUT_DIR / f"tracker_prepost_model_visualizations_{stamp}.json"
        write_json(vis_path, {"status": status, "report": report})
        print(f"Wrote visualization artifact: {vis_path}")
        if status != 200:
            raise SystemExit(f"Visualization create failed: HTTP {status}")
        for vis_name in VISUALIZATIONS:
            vis = first_by_name(
                fetch_or_fail(api, "visualizations.json?paging=false&fields=id,name&filter=name:ilike:POC - Training Outcomes -").get("visualizations") or [],
                vis_name,
            )
            if vis:
                api.set_private_sharing("visualization", vis["id"])

    current_dashboard = fetch_or_fail(
        api,
        f"dashboards/{training_dashboard['id']}.json?fields=id,name,sharing,user[id,username],dashboardItems[id,x,y,width,height,visualization[id,name],eventChart[id,name]]",
    )
    existing_item_names = {
        normalize((item.get("visualization") or {}).get("name")) or normalize((item.get("eventChart") or {}).get("name"))
        for item in current_dashboard.get("dashboardItems") or []
    }
    fresh_visualizations = fetch_or_fail(api, "visualizations.json?paging=false&fields=id,name&filter=name:ilike:POC - Training Outcomes -").get("visualizations") or []
    append_items = []
    for vis_name in VISUALIZATIONS:
        if vis_name in existing_item_names:
            continue
        vis = first_by_name(fresh_visualizations, vis_name)
        if not vis:
            continue
        append_items.append(vis)

    if append_items:
        dashboard_items = current_dashboard.get("dashboardItems") or []
        max_y = max((int(item.get("y") or 0) for item in dashboard_items), default=0)
        last_row_items = [item for item in dashboard_items if int(item.get("y") or 0) == max_y]
        next_x = 12 * len(last_row_items)
        next_y = max_y
        for vis in append_items:
            if next_x >= 48:
                next_x = 0
                next_y += 8
            dashboard_items.append(
                {
                    "x": next_x,
                    "y": next_y,
                    "width": 12,
                    "height": 8,
                    "visualization": {"id": vis["id"]},
                }
            )
            next_x += 12
        update_payload = {
            "id": current_dashboard["id"],
            "name": current_dashboard["name"],
            "dashboardItems": dashboard_items,
        }
        status, report = api.put(f"dashboards/{current_dashboard['id']}", update_payload)
        dashboard_path = OUTPUT_DIR / f"tracker_prepost_model_dashboard_update_{stamp}.json"
        write_json(dashboard_path, {"status": status, "report": report, "payload": update_payload})
        print(f"Wrote dashboard artifact: {dashboard_path}")
        if status != 200:
            raise SystemExit(f"Dashboard update failed: HTTP {status}")

    events_payload = fetch_or_fail(
        api,
        "events.json?program=l2ID8Y8XC3M&programStage=PKSwRZ8G4B6&fields=event,status,trackedEntityInstance,lastUpdated,dataValues[dataElement,value]",
    )
    events = events_payload.get("events") or []
    tei_ids = sorted({normalize(event.get("trackedEntityInstance")) for event in events if normalize(event.get("trackedEntityInstance"))})

    tei_updates = []
    for tei_id in tei_ids:
        tei = fetch_or_fail(api, f"trackedEntityInstances/{tei_id}.json?fields=trackedEntityInstance,trackedEntityType,orgUnit,attributes[attribute,value]")
        related = [event for event in events if normalize(event.get("trackedEntityInstance")) == tei_id and event.get("dataValues")]
        pre_score = None
        post_score = None
        for event in sorted(related, key=lambda row: normalize(row.get("lastUpdated"))):
            data_values = {normalize(dv.get("dataElement")): normalize(dv.get("value")) for dv in event.get("dataValues") or []}
            selector = normalize(data_values.get(PRE_TEST_SELECTOR_DE))
            if selector == PRE_TEST_SELECTOR_CODE:
                pre_score = compute_score(data_values, PRE_QUESTIONS)
            elif selector == POST_TEST_SELECTOR_CODE:
                post_score = compute_score(data_values, POST_QUESTIONS)
        current_attrs = {normalize(row.get("attribute")): normalize(row.get("value")) for row in tei.get("attributes") or []}
        target_attrs = dict(current_attrs)
        if pre_score is not None:
            target_attrs[pre_tea] = str(pre_score)
        if post_score is not None:
            target_attrs[post_tea] = str(post_score)
        if pre_score is not None and post_score is not None:
            target_attrs[improvement_tea] = str(post_score - pre_score)
        attr_rows = [{"attribute": attr_id, "value": value} for attr_id, value in sorted(target_attrs.items()) if normalize(value) != ""]
        if attr_rows != (tei.get("attributes") or []):
            payload = {
                "trackedEntityInstance": tei["trackedEntityInstance"],
                "trackedEntityType": tei["trackedEntityType"],
                "orgUnit": tei["orgUnit"],
                "attributes": attr_rows,
            }
            tei_updates.append(payload)
            if args.apply:
                status, report = api.put(f"trackedEntityInstances/{tei_id}", payload)
                if status not in {200, 204}:
                    raise SystemExit(f"TEI update failed for {tei_id}: HTTP {status} {report}")

    sync_path = OUTPUT_DIR / f"tracker_prepost_model_sync_{stamp}.json"
    write_json(sync_path, {"teiUpdates": tei_updates, "eventCount": len(events)})
    print(f"Wrote sync artifact: {sync_path}")

    readback = {
        "trackedEntityAttributes": fetch_or_fail(api, "trackedEntityAttributes.json?paging=false&fields=id,name,shortName,valueType,aggregationType&filter=name:ilike:POC - Tracker -"),
        "programIndicators": fetch_or_fail(api, f"programIndicators.json?paging=false&fields=id,name,code,analyticsType,aggregationType,expression,filter&filter=program.id:eq:{TRACKER_PROGRAM_ID}"),
        "visualizations": fetch_or_fail(api, "visualizations.json?paging=false&fields=id,name,sharing,user[id,username],dataDimensionItems[dataDimensionItemType,programIndicator[id]]&filter=name:ilike:POC - Training Outcomes -"),
        "dashboard": fetch_or_fail(api, f"dashboards/{training_dashboard['id']}.json?fields=id,name,sharing,dashboardItems[id,x,y,width,height,visualization[id,name],eventChart[id,name]]"),
    }
    readback_path = OUTPUT_DIR / f"tracker_prepost_model_readback_{stamp}.json"
    write_json(readback_path, readback)
    print(f"Wrote readback: {readback_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
