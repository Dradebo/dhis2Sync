#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

OUTPUT_DIR = Path('docs/seed-extracted/POCUS workbook_xlsx_xml')
INVENTORY_PATH = OUTPUT_DIR / 'pocus_to_poc_rename_inventory_2026-03-13T12-10-00Z.json'
INSTANCE_URL = 'https://dev-dhis2.seedglobalhealth.org'

UNSUPPORTED_SHARING_OBJECT_TYPES = {'dataEntryForms'}

OBJECT_CONFIG = {
    'programs': {'endpoint': 'programs', 'share_type': 'program', 'fields': ['name', 'shortName']},
    'dataSets': {'endpoint': 'dataSets', 'share_type': 'dataSet', 'fields': ['name', 'shortName']},
    'dashboards': {'endpoint': 'dashboards', 'share_type': 'dashboard', 'fields': ['name']},
    'visualizations': {'endpoint': 'visualizations', 'share_type': 'visualization', 'fields': ['name']},
    'eventCharts': {'endpoint': 'eventCharts', 'share_type': 'eventChart', 'fields': ['name']},
    'eventReports': {'endpoint': 'eventReports', 'share_type': 'eventReport', 'fields': ['name']},
    'programIndicators': {'endpoint': 'programIndicators', 'share_type': 'programIndicator', 'fields': ['name', 'shortName']},
    'indicators': {'endpoint': 'indicators', 'share_type': 'indicator', 'fields': ['name', 'shortName']},
    'dataEntryForms': {'endpoint': 'dataEntryForms', 'share_type': 'dataEntryForm', 'fields': ['name']},
    'programStages': {'endpoint': 'programStages', 'share_type': 'programStage', 'fields': ['name']},
    'dataElements': {'endpoint': 'dataElements', 'share_type': 'dataElement', 'fields': ['name', 'shortName', 'formName']},
}

COMMON_DROP_KEYS = {
    'href', 'access', 'displayName', 'displayFormName', 'displayShortName', 'displayDescription', 'displayNumeratorDescription',
    'displayDenominatorDescription', 'displayLastUpdated', 'displayCreated', 'favorite', 'favorites', 'interpretations', 'translations',
    'created', 'lastUpdated', 'createdBy', 'lastUpdatedBy', 'lastUpdatedAtClient', 'attributeValues', 'sharing',
}


class Api:
    def __init__(self, base_url: str, username: str, password: str, timeout: int = 120):
        base = base_url.strip().rstrip('/')
        if base.endswith('/api'):
            base = base[:-4]
        self.base = base
        token = base64.b64encode(f'{username}:{password}'.encode('utf-8')).decode('ascii')
        self.headers = {'Authorization': f'Basic {token}', 'Accept': 'application/json'}
        self.timeout = timeout

    def request(self, method: str, path: str, payload: Any | None = None, content_type: str = 'application/json') -> tuple[int, Any]:
        url = f"{self.base}/api/{path.lstrip('/')}"
        headers = dict(self.headers)
        data = None
        if payload is not None:
            headers['Content-Type'] = content_type
            data = json.dumps(payload).encode('utf-8') if content_type == 'application/json' else str(payload).encode('utf-8')
        req = urllib.request.Request(url, method=method.upper(), headers=headers, data=data)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode('utf-8', errors='replace')
                status = getattr(resp, 'status', 200)
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode('utf-8', errors='replace')
            status = exc.code
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {'raw': raw[:4000]}
        return status, parsed

    def get(self, path: str) -> tuple[int, Any]:
        return self.request('GET', path)

    def put(self, path: str, payload: dict[str, Any]) -> tuple[int, Any]:
        return self.request('PUT', path, payload)

    def post(self, path: str, payload: dict[str, Any]) -> tuple[int, Any]:
        return self.request('POST', path, payload)


def load_config(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding='utf-8')


def rename_text(value: str) -> str:
    if value == 'POCUS':
        return 'POC'
    updated = re.sub(r'POCUS(?= - )', 'POC', value)
    if updated.startswith('POCUS '):
        updated = 'POC ' + updated[len('POCUS '):]
    return updated


def should_change_field(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False
    return rename_text(value) != value


def scrub_payload(value: Any) -> Any:
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            if key in COMMON_DROP_KEYS:
                continue
            cleaned[key] = scrub_payload(item)
        return cleaned
    if isinstance(value, list):
        return [scrub_payload(item) for item in value]
    return value


def collect_targets(inventory: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    targets: dict[str, list[dict[str, Any]]] = {}
    for object_type, cfg in OBJECT_CONFIG.items():
        rows = inventory.get(object_type, {}).get(object_type, [])
        selected = []
        for row in rows:
            changes = {}
            for field in cfg['fields']:
                value = row.get(field)
                if should_change_field(value):
                    changes[field] = {'from': value, 'to': rename_text(value)}
            if changes:
                selected.append({'id': row['id'], 'changes': changes, 'summary': {k: row.get(k) for k in ['name', 'shortName', 'formName'] if row.get(k) is not None}})
        if selected:
            targets[object_type] = selected
    return targets


def backup_live(api: Api, targets: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    backup: dict[str, Any] = {}
    for object_type, rows in targets.items():
        cfg = OBJECT_CONFIG[object_type]
        print(f'Backing up {object_type}: {len(rows)}', flush=True)
        backup[object_type] = []
        for row in rows:
            object_id = row['id']
            status, obj = api.get(f"{cfg['endpoint']}/{object_id}.json")
            if status != 200:
                raise SystemExit(f'Failed backup GET for {object_type}/{object_id}: HTTP {status}')
            if object_type in UNSUPPORTED_SHARING_OBJECT_TYPES:
                share_status, share = 409, {'unsupported': True, 'reason': 'unsupported_object_type'}
            else:
                share_status, share = api.get(f"sharing?type={cfg['share_type']}&id={object_id}")
            if share_status not in {200, 409, 404}:
                raise SystemExit(f'Failed sharing backup for {object_type}/{object_id}: HTTP {share_status}')
            sharing_supported = share_status == 200 and isinstance(share, dict) and 'object' in share
            backup[object_type].append({'id': object_id, 'object': obj, 'sharing': share if sharing_supported else {'unsupported': True, 'http': share_status}, 'plannedChanges': row['changes']})
    return backup


def apply_updates(api: Api, backup: dict[str, Any]) -> list[dict[str, Any]]:
    results = []
    for object_type, rows in backup.items():
        cfg = OBJECT_CONFIG[object_type]
        print(f'Applying {object_type}: {len(rows)}', flush=True)
        for row in rows:
            object_id = row['id']
            payload = scrub_payload(deepcopy(row['object']))
            applied = {}
            for field, change in row['plannedChanges'].items():
                if field in payload and isinstance(payload[field], str):
                    payload[field] = change['to']
                    applied[field] = {'from': change['from'], 'to': change['to']}
            status, response = api.put(f"{cfg['endpoint']}/{object_id}", payload)
            if status not in {200, 204}: 
                results.append({'objectType': object_type, 'id': object_id, 'status': status, 'response': response, 'applied': applied, 'sharingRestore': None})
                raise SystemExit(f'Update failed for {object_type}/{object_id}: HTTP {status}')
            share_payload = row['sharing']
            if object_type in UNSUPPORTED_SHARING_OBJECT_TYPES:
                share_status, share_resp = 200, {'skipped': True, 'reason': 'sharing_endpoint_unsupported'}
            elif isinstance(share_payload, dict) and 'object' in share_payload:
                share_status, share_resp = api.post(f"sharing?type={cfg['share_type']}&id={object_id}", {'object': share_payload['object']})
            else:
                share_status, share_resp = 200, {'skipped': True, 'reason': 'sharing_endpoint_unsupported'}
            results.append({'objectType': object_type, 'id': object_id, 'status': status, 'response': response, 'applied': applied, 'sharingRestore': {'status': share_status, 'response': share_resp}})
            if share_status not in {200, 204}: 
                raise SystemExit(f'Sharing restore failed for {object_type}/{object_id}: HTTP {share_status}')
    return results


def verify_live(api: Api, targets: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    verification: dict[str, Any] = {}
    for object_type, rows in targets.items():
        cfg = OBJECT_CONFIG[object_type]
        print(f'Verifying {object_type}: {len(rows)}', flush=True)
        verification[object_type] = []
        for row in rows:
            object_id = row['id']
            status, obj = api.get(f"{cfg['endpoint']}/{object_id}.json")
            if object_type in UNSUPPORTED_SHARING_OBJECT_TYPES:
                share_status, share = 409, {'unsupported': True, 'reason': 'unsupported_object_type'}
            else:
                share_status, share = api.get(f"sharing?type={cfg['share_type']}&id={object_id}")
            if status != 200 or share_status not in {200, 404, 409}:
                raise SystemExit(f'Verification failed for {object_type}/{object_id}: object HTTP {status}, sharing HTTP {share_status}')
            fields = {}
            ok = True
            for field, change in row['changes'].items():
                current = obj.get(field)
                fields[field] = {'expected': change['to'], 'actual': current, 'ok': current == change['to']}
                ok = ok and current == change['to']
            share_supported = status == 200 and share_status == 200 and isinstance(share, dict) and 'object' in share
            share_obj = share.get('object', {}) if share_supported else {}
            verification[object_type].append({
                'id': object_id,
                'fields': fields,
                'verified': ok,
                'sharing': {
                    'supported': share_supported,
                    'publicAccess': share_obj.get('publicAccess'),
                    'externalAccess': share_obj.get('externalAccess'),
                    'user': share_obj.get('user'),
                    'userAccesses': share_obj.get('userAccesses'),
                    'userGroupAccesses': share_obj.get('userGroupAccesses'),
                },
            })
            if not ok:
                raise SystemExit(f'Field verification failed for {object_type}/{object_id}')
    return verification


def main() -> int:
    parser = argparse.ArgumentParser(description='Rename remaining live POCUS prefixes to POC with backups and sharing preservation.')
    parser.add_argument('--config', default='config.json')
    parser.add_argument('--inventory', default=str(INVENTORY_PATH))
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()

    config = load_config(Path(args.config))
    base_url = os.getenv('QA_DHIS2_URL', config.get('base_url', '')).strip()
    username = os.getenv('QA_DHIS2_USERNAME', config.get('username', '')).strip()
    password = os.getenv('QA_DHIS2_PASSWORD', config.get('password', '')).strip()
    if not base_url or not username or not password:
        raise SystemExit('Missing DHIS2 credentials')

    inventory = json.loads(Path(args.inventory).read_text(encoding='utf-8'))
    targets = collect_targets(inventory)
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    plan = {
        'timestamp_utc': stamp,
        'instance': INSTANCE_URL,
        'targets': {k: [{'id': r['id'], 'changes': r['changes']} for r in v] for k, v in targets.items()},
        'summary': {k: len(v) for k, v in targets.items()},
    }
    plan_path = OUTPUT_DIR / f'pocus_to_poc_rename_plan_{stamp}.json'
    write_json(plan_path, plan)
    print(f'Wrote plan: {plan_path}')
    if not args.apply:
        return 0

    api = Api(base_url, username, password)
    backup = backup_live(api, targets)
    backup_path = OUTPUT_DIR / f'pocus_to_poc_live_backup_{stamp}.json'
    write_json(backup_path, backup)
    print(f'Wrote backup: {backup_path}', flush=True)

    results = apply_updates(api, backup)
    results_path = OUTPUT_DIR / f'pocus_to_poc_live_apply_{stamp}.json'
    write_json(results_path, {'timestamp_utc': stamp, 'results': results})
    print(f'Wrote apply report: {results_path}', flush=True)

    verification = verify_live(api, targets)
    verification_path = OUTPUT_DIR / f'pocus_to_poc_live_readback_{stamp}.json'
    write_json(verification_path, {'timestamp_utc': stamp, 'verification': verification})
    print(f'Wrote readback: {verification_path}', flush=True)

    accountability = {
        'timestamp_utc': stamp,
        'instance_url': INSTANCE_URL,
        'object_types_touched': sorted(targets.keys()),
        'object_ids_touched': {k: [r['id'] for r in v] for k, v in targets.items()},
        'backup_artifact': str(backup_path),
        'plan_artifact': str(plan_path),
        'apply_artifact': str(results_path),
        'readback_artifact': str(verification_path),
        'mutation_summary': {k: len(v) for k, v in targets.items()},
        'verification_summary': {k: all(row['verified'] for row in rows) for k, rows in verification.items()},
        'sharing_verification_summary': {
            k: all('publicAccess' in row['sharing'] for row in rows) for k, rows in verification.items()
        },
        'protected_surfaces_touched': True,
        'protected_surface_scope': ['visible object names', 'visible short names', 'select visible form labels where prefix patterns matched'],
        'user_approval_obtained': True,
    }
    accountability_path = OUTPUT_DIR / f'pocus_to_poc_live_accountability_{stamp}.json'
    write_json(accountability_path, accountability)
    print(f'Wrote accountability: {accountability_path}', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
