#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DATASET_ID = "kiRLtIkWxiT"
FORM_ID = "X8MJWt6fcjM"

SECTION_SCANS = "aUSdELv001A"
SECTION_REFERRALS = "DeZ7CbMsugU"
SECTION_CESAREANS = "fpBfoBGTsob"
SECTION_COMPLICATIONS = "xSgvbv0QgRl"

DE_TOTAL_SCANS = "OtspK3Hb14g"
DE_REFERRALS_ANY = "AAEyjGeJDBp"
DE_REF_SPECIALIST_ANC = "G8h6umGmXGL"
DE_REF_HOSPITAL_ANC = "iUbiSmdmCgX"
DE_REF_IMAGING_ANC = "mUHRP9lUz2u"
DE_REF_ANTENATAL_COMBINED = "WzBKqxvdDQi"
DE_CESAREAN_COMBINED = "NmLvCcKZ1Wf"
DE_OTHER_CESAREAN_COMBINED = "Wf6PYx6L8RX"
DE_FETAL_DISTRESS = "ISQzc0fXLlQ"

DE_REF_SPECIALIST_MW = "PQ7eKB7mmyP"
DE_REF_HOSPITAL_MW = "nbFsoEW6DVs"
DE_REF_IMAGING_MW = "o5guhet8rw2"
DE_PLANNED_US = "KgIqvvzBYoc"
DE_EMERGENT_US = "BVvXkuqTi1q"
DE_OTHER_CESAREAN_PLANNED = "ANraaoVe9a8"
DE_OTHER_CESAREAN_EMERGENT = "TLfXeTSoJD2"

NEW_DE_IDS = [
    DE_REF_SPECIALIST_MW,
    DE_REF_HOSPITAL_MW,
    DE_REF_IMAGING_MW,
    DE_OTHER_CESAREAN_COMBINED,
]

LEGACY_DE_IDS = [
    DE_REF_ANTENATAL_COMBINED,
    DE_PLANNED_US,
    DE_EMERGENT_US,
    DE_OTHER_CESAREAN_PLANNED,
    DE_OTHER_CESAREAN_EMERGENT,
]

OUT_DIR = Path("docs/seed-extracted/POCUS workbook_xlsx_xml")


class Api:
    def __init__(self, base_url: str, username: str, password: str, timeout: int = 120):
        base = base_url.rstrip("/")
        if base.endswith("/api"):
            base = base[:-4]
        token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        self.base = base
        self.timeout = timeout
        self.headers = {
            "Authorization": f"Basic {token}",
            "Accept": "application/json",
        }

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> tuple[int, Any]:
        if path.startswith("http://") or path.startswith("https://"):
            url = path
        else:
            url = f"{self.base}/api/{path.lstrip('/')}"
        headers = dict(self.headers)
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, headers=headers, method=method.upper(), data=data)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                status = getattr(resp, "status", 200)
        except urllib.error.HTTPError as exc:  # type: ignore[attr-defined]
            raw = exc.read().decode("utf-8", errors="replace")
            status = exc.code
        try:
            return status, json.loads(raw)
        except Exception:
            return status, raw

    def get(self, path: str) -> tuple[int, Any]:
        return self.request("GET", path)

    def post(self, path: str, payload: dict[str, Any]) -> tuple[int, Any]:
        return self.request("POST", path, payload)


def now_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def load_config(path: str) -> tuple[str, str, str]:
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    base = os.getenv("QA_DHIS2_URL", cfg.get("base_url", "")).strip()
    username = os.getenv("QA_DHIS2_USERNAME", cfg.get("username", "")).strip()
    password = os.getenv("QA_DHIS2_PASSWORD", cfg.get("password", "")).strip()
    if not base or not username or not password:
        raise SystemExit("Missing DHIS2 credentials")
    return base, username, password


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def fetch_json(api: Api, path: str) -> dict[str, Any]:
    status, payload = api.get(path)
    if status != 200 or not isinstance(payload, dict):
        raise SystemExit(f"GET failed for {path}: HTTP {status}")
    return payload


def fetch_data_element(api: Api, de_id: str) -> dict[str, Any]:
    fields = (
        "id,name,shortName,formName,code,description,aggregationType,valueType,domainType,zeroIsSignificant,"
        "categoryCombo[id,name],sharing,publicAccess,externalAccess,"
        "userGroupAccesses[id,access,userGroup[id,name]],userAccesses[id,access,user[id,name]]"
    )
    return fetch_json(api, f"dataElements/{de_id}.json?fields={urllib.parse.quote(fields, safe='[],=')}")


def fetch_dataset(api: Api) -> dict[str, Any]:
    fields = (
        "id,name,shortName,periodType,expiryDays,timelyDays,openFuturePeriods,openPeriodsAfterCoEndDate,"
        "notifyCompletingUser,fieldCombinationRequired,validCompleteOnly,noValueRequiresComment,skipOffline,"
        "dataElementDecoration,renderAsTabs,renderHorizontally,compulsoryFieldsCompleteOnly,mobile,"
        "publicAccess,externalAccess,sharing,userGroupAccesses[id,access,userGroup[id,name]],"
        "userAccesses[id,access,user[id,name]],categoryCombo[id,name],workflow[id,name],"
        "dataEntryForm[id,name],organisationUnits[id],"
        "dataSetElements[dataElement[id]],"
        "sections[id,name,sortOrder,dataElements[id]]"
    )
    return fetch_json(api, f"dataSets/{DATASET_ID}.json?fields={urllib.parse.quote(fields, safe='[],=')}")


def fetch_form(api: Api) -> dict[str, Any]:
    fields = (
        "id,name,htmlCode,lastUpdated,lastUpdatedBy[id,name],sharing,publicAccess,externalAccess,"
        "userGroupAccesses[id,access,userGroup[id,name]],userAccesses[id,access,user[id,name]]"
    )
    return fetch_json(api, f"dataEntryForms/{FORM_ID}.json?fields={urllib.parse.quote(fields, safe='[],=')}")


def fetch_sections(api: Api) -> list[dict[str, Any]]:
    fields = "id,name,sortOrder,dataSet[id],dataElements[id]"
    payload = fetch_json(
        api,
        f"sections.json?filter=dataSet.id:eq:{DATASET_ID}&fields={urllib.parse.quote(fields, safe='[],=')}&paging=false",
    )
    return payload.get("sections", [])


def data_element_exists(api: Api, de_id: str) -> bool:
    status, _payload = api.get(f"dataElements/{de_id}.json?fields=id")
    return status == 200


def fetch_data_element_brief(api: Api, de_id: str) -> dict[str, Any] | None:
    status, payload = api.get(f"dataElements/{de_id}.json?fields=id,name,shortName,formName")
    if status == 200 and isinstance(payload, dict):
        return payload
    return None


def search_data_elements_by_name(api: Api, term: str) -> list[dict[str, Any]]:
    fields = "id,name,shortName,formName"
    path = f"dataElements.json?filter=name:ilike:{urllib.parse.quote(term)}&fields={urllib.parse.quote(fields, safe='[],=')}&paging=false"
    payload = fetch_json(api, path)
    return payload.get("dataElements", [])


def build_new_de_payloads(proto: dict[str, Any], combined_cesarean_proto: dict[str, Any]) -> list[dict[str, Any]]:
    base = {
        "aggregationType": proto["aggregationType"],
        "valueType": proto["valueType"],
        "domainType": proto["domainType"],
        "zeroIsSignificant": proto["zeroIsSignificant"],
        "categoryCombo": {"id": proto["categoryCombo"]["id"]},
        "publicAccess": proto["sharing"]["public"],
        "externalAccess": proto["sharing"]["external"],
        "userGroupAccesses": [],
        "userAccesses": [],
    }
    return [
        {
            **base,
            "id": DE_REF_SPECIALIST_MW,
            "name": "POC - USLB - 2b. i) Maternity ward referrals - specialist physician",
            "shortName": "MW referrals - specialist physician",
            "formName": "How many referrals were to a specialist physician at his/her clinic? (Maternity ward)",
        },
        {
            **base,
            "id": DE_REF_HOSPITAL_MW,
            "name": "POC - USLB - 2b. ii) Maternity ward referrals - hospital",
            "shortName": "MW referrals - hospital",
            "formName": "How many referrals were made to the hospital? (Maternity ward)",
        },
        {
            **base,
            "id": DE_REF_IMAGING_MW,
            "name": "POC - USLB - 2b. iii) Maternity ward referrals - additional imaging",
            "shortName": "MW referrals - additional imaging",
            "formName": "How many referrals were made for the patient to receive additional imaging? (Maternity ward)",
        },
        {
            **{
                "aggregationType": combined_cesarean_proto["aggregationType"],
                "valueType": combined_cesarean_proto["valueType"],
                "domainType": combined_cesarean_proto["domainType"],
                "zeroIsSignificant": combined_cesarean_proto["zeroIsSignificant"],
                "categoryCombo": {"id": combined_cesarean_proto["categoryCombo"]["id"]},
                "publicAccess": combined_cesarean_proto["sharing"]["public"],
                "externalAccess": combined_cesarean_proto["sharing"]["external"],
                "userGroupAccesses": [],
                "userAccesses": [],
            },
            "id": DE_OTHER_CESAREAN_COMBINED,
            "name": "POC - USLB - 3b. Other cesareans",
            "shortName": "Other cesareans",
            "formName": "How many other cesareans were performed?",
        },
    ]


def preflight_collision_check(api: Api, new_payloads: list[dict[str, Any]]) -> dict[str, Any]:
    collisions = {"ids": [], "names": []}
    for item in new_payloads:
        existing = fetch_data_element_brief(api, item["id"])
        if existing and existing.get("name") != item["name"]:
            collisions["ids"].append({"id": item["id"], "name": item["name"], "existing": existing})
        matches = search_data_elements_by_name(api, item["name"])
        filtered = [match for match in matches if match.get("name") == item["name"] and match.get("id") != item["id"]]
        if filtered:
            collisions["names"].append({"proposed": item["name"], "matches": filtered})
    return collisions


def update_legacy_des(existing: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    updated: list[dict[str, Any]] = []
    ref = dict(existing[DE_REF_ANTENATAL_COMBINED])
    ref.update(
        {
            "name": "POC - USLB - Legacy combined antenatal referral outcome",
            "shortName": "Legacy combined ANC referral outcome",
            "formName": "Legacy combined antenatal referral outcome (do not use)",
            "categoryCombo": {"id": ref["categoryCombo"]["id"]},
            "publicAccess": ref["sharing"]["public"],
            "externalAccess": ref["sharing"]["external"],
            "userGroupAccesses": [],
            "userAccesses": [],
        }
    )
    ref.pop("sharing", None)
    updated.append(ref)

    for de_id, name, short_name, form_name in [
        (
            DE_PLANNED_US,
            "POC - USLB - Legacy planned cesareans due to ultrasound finding",
            "Legacy planned cesareans",
            "Legacy planned cesareans due to ultrasound finding (do not use)",
        ),
        (
            DE_EMERGENT_US,
            "POC - USLB - Legacy emergent cesareans due to ultrasound finding",
            "Legacy emergent cesareans",
            "Legacy emergent cesareans due to ultrasound finding (do not use)",
        ),
        (
            DE_OTHER_CESAREAN_PLANNED,
            "POC - USLB - Legacy planned other cesareans",
            "Legacy planned other cesareans",
            "Legacy planned other cesareans (do not use)",
        ),
        (
            DE_OTHER_CESAREAN_EMERGENT,
            "POC - USLB - Legacy emergent other cesareans",
            "Legacy emergent other cesareans",
            "Legacy emergent other cesareans (do not use)",
        ),
    ]:
        legacy = dict(existing[de_id])
        legacy.update(
            {
                "name": name,
                "shortName": short_name,
                "formName": form_name,
                "categoryCombo": {"id": legacy["categoryCombo"]["id"]},
                "publicAccess": legacy["sharing"]["public"],
                "externalAccess": legacy["sharing"]["external"],
                "userGroupAccesses": [],
                "userAccesses": [],
            }
        )
        legacy.pop("sharing", None)
        updated.append(legacy)

    ces = dict(existing[DE_CESAREAN_COMBINED])
    ces.update(
        {
            "name": "POC - USLB - 3. Cesareans due to an ultrasound finding",
            "shortName": "Cesareans due to an ultrasound finding",
            "formName": "How many cesareans were performed due to an ultrasound scan finding?",
            "categoryCombo": {"id": ces["categoryCombo"]["id"]},
            "publicAccess": ces["sharing"]["public"],
            "externalAccess": ces["sharing"]["external"],
            "userGroupAccesses": [],
            "userAccesses": [],
        }
    )
    ces.pop("sharing", None)
    updated.append(ces)
    return updated


def update_dataset(dataset: dict[str, Any]) -> dict[str, Any]:
    ds = dict(dataset)
    existing_ids = [item["dataElement"]["id"] for item in ds.get("dataSetElements", [])]
    wanted_ids = [
        DE_TOTAL_SCANS,
        DE_REFERRALS_ANY,
        DE_REF_SPECIALIST_ANC,
        DE_REF_HOSPITAL_ANC,
        DE_REF_IMAGING_ANC,
        DE_REF_SPECIALIST_MW,
        DE_REF_HOSPITAL_MW,
        DE_REF_IMAGING_MW,
        DE_CESAREAN_COMBINED,
        DE_OTHER_CESAREAN_COMBINED,
        DE_FETAL_DISTRESS,
        "kI4LTYZQWhc",
        "hXRzid66BUw",
        "bw7Bywc9LFT",
        "kh18gdWtwXT",
        "noe76vlG8kd",
        "KVAHfYPLeLR",
    ]
    dedup_ids: list[str] = []
    for de_id in wanted_ids:
        if de_id not in dedup_ids:
            dedup_ids.append(de_id)
    ds["dataSetElements"] = [{"dataElement": {"id": de_id}} for de_id in dedup_ids]

    section_map = {sec["id"]: sec for sec in ds.get("sections", [])}
    section_map[SECTION_SCANS]["dataElements"] = [{"id": DE_TOTAL_SCANS}]
    section_map[SECTION_REFERRALS]["dataElements"] = [
        {"id": DE_REFERRALS_ANY},
        {"id": DE_REF_SPECIALIST_ANC},
        {"id": DE_REF_HOSPITAL_ANC},
        {"id": DE_REF_IMAGING_ANC},
        {"id": DE_REF_SPECIALIST_MW},
        {"id": DE_REF_HOSPITAL_MW},
        {"id": DE_REF_IMAGING_MW},
    ]
    section_map[SECTION_CESAREANS]["dataElements"] = [
        {"id": DE_CESAREAN_COMBINED},
        {"id": DE_OTHER_CESAREAN_COMBINED},
        {"id": DE_FETAL_DISTRESS},
    ]
    section_map[SECTION_COMPLICATIONS]["dataElements"] = [
        {"id": "kI4LTYZQWhc"},
        {"id": "hXRzid66BUw"},
        {"id": "bw7Bywc9LFT"},
        {"id": "kh18gdWtwXT"},
        {"id": "noe76vlG8kd"},
        {"id": "KVAHfYPLeLR"},
    ]
    ds["sections"] = [
        section_map[SECTION_SCANS],
        section_map[SECTION_REFERRALS],
        section_map[SECTION_CESAREANS],
        section_map[SECTION_COMPLICATIONS],
    ]

    if ds.get("categoryCombo"):
        ds["categoryCombo"] = {"id": ds["categoryCombo"]["id"]}
    if ds.get("workflow"):
        ds["workflow"] = {"id": ds["workflow"]["id"]}
    ds["dataEntryForm"] = {"id": FORM_ID}
    ds["organisationUnits"] = [{"id": ou["id"]} for ou in ds.get("organisationUnits", [])]
    sharing = ds.get("sharing") or {}
    ds["publicAccess"] = sharing.get("public", ds.get("publicAccess"))
    ds["externalAccess"] = sharing.get("external", ds.get("externalAccess", False))
    ds["userGroupAccesses"] = []
    ds["userAccesses"] = [
        {"id": user_id, "access": access_info["access"]}
        for user_id, access_info in (sharing.get("users") or {}).items()
    ]
    ds.pop("sharing", None)
    return ds


def update_sections(sections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    section_map = {sec["id"]: dict(sec) for sec in sections}
    section_map[SECTION_SCANS]["dataElements"] = [{"id": DE_TOTAL_SCANS}, {"id": DE_REFERRALS_ANY}]
    section_map[SECTION_REFERRALS]["dataElements"] = [
        {"id": DE_REF_SPECIALIST_ANC},
        {"id": DE_REF_HOSPITAL_ANC},
        {"id": DE_REF_IMAGING_ANC},
        {"id": DE_REF_SPECIALIST_MW},
        {"id": DE_REF_HOSPITAL_MW},
        {"id": DE_REF_IMAGING_MW},
    ]
    section_map[SECTION_CESAREANS]["dataElements"] = [
        {"id": DE_CESAREAN_COMBINED},
        {"id": DE_OTHER_CESAREAN_COMBINED},
        {"id": DE_FETAL_DISTRESS},
    ]
    section_map[SECTION_COMPLICATIONS]["dataElements"] = [
        {"id": "kI4LTYZQWhc"},
        {"id": "hXRzid66BUw"},
        {"id": "bw7Bywc9LFT"},
        {"id": "kh18gdWtwXT"},
        {"id": "noe76vlG8kd"},
        {"id": "KVAHfYPLeLR"},
    ]
    ordered = [SECTION_SCANS, SECTION_REFERRALS, SECTION_CESAREANS, SECTION_COMPLICATIONS]
    updated: list[dict[str, Any]] = []
    for sec_id in ordered:
        sec = section_map[sec_id]
        sec["dataSet"] = {"id": DATASET_ID}
        updated.append(sec)
    return updated


def main() -> int:
    parser = argparse.ArgumentParser(description="Clean up USLB cesarean metadata to use combined planned/emergent DEs and rewire dataset sections.")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    base, username, password = load_config(args.config)
    api = Api(base, username, password)
    stamp = now_stamp()

    existing_des = {
        de_id: fetch_data_element(api, de_id)
        for de_id in [
            DE_REF_SPECIALIST_ANC,
            DE_REF_HOSPITAL_ANC,
            DE_REF_IMAGING_ANC,
            DE_REF_ANTENATAL_COMBINED,
            DE_CESAREAN_COMBINED,
            DE_PLANNED_US,
            DE_EMERGENT_US,
            DE_OTHER_CESAREAN_PLANNED,
            DE_OTHER_CESAREAN_EMERGENT,
        ]
    }
    dataset = fetch_dataset(api)
    sections = fetch_sections(api)
    form = fetch_form(api)

    backup = {
        "timestampUtc": stamp,
        "instanceUrl": api.base,
        "dataset": dataset,
        "sections": sections,
        "form": form,
        "affectedDataElements": existing_des,
    }
    backup_path = OUT_DIR / f"uslb_q2_q3_metadata_backup_{stamp}.json"
    write_json(backup_path, backup)

    new_data_elements = build_new_de_payloads(existing_des[DE_REF_SPECIALIST_ANC], existing_des[DE_CESAREAN_COMBINED])
    collisions = preflight_collision_check(api, new_data_elements)
    if collisions["ids"] or collisions["names"]:
        collision_path = OUT_DIR / f"uslb_q2_q3_metadata_collision_{stamp}.json"
        write_json(collision_path, collisions)
        raise SystemExit(f"Collision detected; review {collision_path}")
    legacy_updates = update_legacy_des(existing_des)
    updated_dataset = update_dataset(dataset)
    updated_sections = update_sections(sections)
    payload = {
        "dataElements": new_data_elements + legacy_updates,
        "dataSets": [updated_dataset],
        "sections": updated_sections,
    }

    dry_status, dry_payload = api.post("metadata?importStrategy=CREATE_AND_UPDATE&atomicMode=ALL&dryRun=true", payload)
    apply_status = 0
    apply_payload: Any = {"status": "skipped"}
    if args.apply and dry_status == 200:
        apply_status, apply_payload = api.post("metadata?importStrategy=CREATE_AND_UPDATE&atomicMode=ALL&dryRun=false", payload)

    report = {
        "timestampUtc": stamp,
        "instanceUrl": api.base,
        "backupArtifact": str(backup_path),
        "newDataElementIds": NEW_DE_IDS,
        "legacyDataElementIds": LEGACY_DE_IDS,
        "dryRun": {"http": dry_status, "payload": dry_payload},
        "apply": {"http": apply_status, "payload": apply_payload},
    }
    report_path = OUT_DIR / f"uslb_q2_q3_metadata_accountability_{stamp}.json"
    write_json(report_path, report)
    print(json.dumps({"backup": str(backup_path), "report": str(report_path)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
