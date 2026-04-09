#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


TRACKER_PROGRAM_ID = "l2ID8Y8XC3M"
TEST_STAGE_ID = "PKSwRZ8G4B6"
TEST_SELECTOR_DE_ID = "EdIWABOG6de"
PRE_OPTION_CODE = "Pre-test"
POST_OPTION_CODE = "Post test"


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
        headers = dict(self.headers)
        data = None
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


def normalize(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def generated_ids(api: Api, count: int) -> list[str]:
    status, payload = api.get(f"system/id.json?limit={count}")
    if status != 200:
        raise SystemExit(f"Failed to generate ids: HTTP {status}")
    return payload.get("codes") or []


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync tracker test-stage hide rules for merged pre/post test stage.")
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
    status, payload = api.get(
        "programStages/PKSwRZ8G4B6.json?fields=id,name,programStageDataElements[sortOrder,dataElement[id,name]]"
    )
    if status != 200:
        raise SystemExit(f"Failed to load test stage: HTTP {status}")

    pre_ids: list[str] = []
    post_ids: list[str] = []
    for row in payload.get("programStageDataElements") or []:
        de = row.get("dataElement") or {}
        de_id = normalize(de.get("id"))
        de_name = normalize(de.get("name")).lower()
        if de_id == TEST_SELECTOR_DE_ID:
            continue
        if "pre-test" in de_name:
            pre_ids.append(de_id)
        elif "post-test" in de_name or "post test" in de_name:
            post_ids.append(de_id)

    status, existing_payload = api.get(
        "programRuleVariables.json?paging=false&filter=program.id:eq:l2ID8Y8XC3M"
        "&fields=id,name,program[id],dataElement[id]"
    )
    if status != 200:
        raise SystemExit(f"Failed to load rule variables: HTTP {status}")
    existing_vars = {normalize(x.get("name")): x for x in existing_payload.get("programRuleVariables") or []}

    status, existing_rules_payload = api.get(
        "programRules.json?paging=false&filter=program.id:eq:l2ID8Y8XC3M"
        "&fields=id,name,program[id],programRuleActions[id,dataElement[id],programRuleActionType]"
    )
    if status != 200:
        raise SystemExit(f"Failed to load program rules: HTTP {status}")
    existing_rules = {normalize(x.get("name")): x for x in existing_rules_payload.get("programRules") or []}

    wanted_var_name = "PRV_TEST_TYPE"
    wanted_pre_rule = "Tracker Test Hide pre-test block when post test selected"
    wanted_post_rule = "Tracker Test Hide post-test block when pre-test selected"

    needed_ids = 0
    if wanted_var_name not in existing_vars:
        needed_ids += 1
    if wanted_pre_rule not in existing_rules:
        needed_ids += 1 + len(pre_ids)
    if wanted_post_rule not in existing_rules:
        needed_ids += 1 + len(post_ids)
    new_ids = generated_ids(api, needed_ids) if needed_ids else []

    def next_id() -> str:
        return new_ids.pop(0)

    variable_id = normalize((existing_vars.get(wanted_var_name) or {}).get("id")) or next_id()
    pre_rule_id = normalize((existing_rules.get(wanted_pre_rule) or {}).get("id")) or next_id()
    post_rule_id = normalize((existing_rules.get(wanted_post_rule) or {}).get("id")) or next_id()

    program_rule_variables = [
        {
            "id": variable_id,
            "name": wanted_var_name,
            "program": {"id": TRACKER_PROGRAM_ID},
            "programStage": {"id": TEST_STAGE_ID},
            "dataElement": {"id": TEST_SELECTOR_DE_ID},
            "useCodeForOptionSet": True,
            "programRuleVariableSourceType": "DATAELEMENT_CURRENT_EVENT",
        }
    ]

    pre_actions = []
    for de_id in pre_ids:
        pre_actions.append(
            {
                "id": next_id(),
                "programRuleActionType": "HIDEFIELD",
                "programRule": {"id": pre_rule_id},
                "dataElement": {"id": de_id},
            }
        )
    post_actions = []
    for de_id in post_ids:
        post_actions.append(
            {
                "id": next_id(),
                "programRuleActionType": "HIDEFIELD",
                "programRule": {"id": post_rule_id},
                "dataElement": {"id": de_id},
            }
        )

    if wanted_pre_rule in existing_rules:
        pre_actions = [
            {
                "id": normalize(action.get("id")),
                "programRuleActionType": "HIDEFIELD",
                "programRule": {"id": pre_rule_id},
                "dataElement": {"id": normalize((action.get("dataElement") or {}).get("id"))},
            }
            for action in (existing_rules[wanted_pre_rule].get("programRuleActions") or [])
            if normalize((action.get("dataElement") or {}).get("id"))
        ]
    if wanted_post_rule in existing_rules:
        post_actions = [
            {
                "id": normalize(action.get("id")),
                "programRuleActionType": "HIDEFIELD",
                "programRule": {"id": post_rule_id},
                "dataElement": {"id": normalize((action.get("dataElement") or {}).get("id"))},
            }
            for action in (existing_rules[wanted_post_rule].get("programRuleActions") or [])
            if normalize((action.get("dataElement") or {}).get("id"))
        ]

    program_rules = [
        {
            "id": pre_rule_id,
            "name": wanted_pre_rule,
            "program": {"id": TRACKER_PROGRAM_ID},
            "priority": 10,
            "condition": f"#{{{wanted_var_name}}} == '{POST_OPTION_CODE}'",
        },
        {
            "id": post_rule_id,
            "name": wanted_post_rule,
            "program": {"id": TRACKER_PROGRAM_ID},
            "priority": 10,
            "condition": f"#{{{wanted_var_name}}} == '{PRE_OPTION_CODE}'",
        },
    ]

    payload = {
        "programRuleVariables": program_rule_variables,
        "programRules": program_rules,
        "programRuleActions": pre_actions + post_actions,
    }
    print(json.dumps({"preIds": pre_ids, "postIds": post_ids, "payload": payload}, indent=2))
    if args.apply:
        status, response = api.post("metadata?importStrategy=CREATE_AND_UPDATE&atomicMode=ALL", payload)
        print(json.dumps({"http": status, "response": response}, indent=2))
        if status == 200:
            link_payload = {
                "programRules": [
                    {
                        "id": pre_rule_id,
                        "programRuleActions": [{"id": row["id"]} for row in pre_actions],
                    },
                    {
                        "id": post_rule_id,
                        "programRuleActions": [{"id": row["id"]} for row in post_actions],
                    },
                ]
            }
            status, response = api.post("metadata?importStrategy=UPDATE&atomicMode=ALL", link_payload)
            print(json.dumps({"linkHttp": status, "linkResponse": response}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
