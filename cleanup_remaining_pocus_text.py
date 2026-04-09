#!/usr/bin/env python3
from __future__ import annotations

import json
import os
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from enhance_tracker_pre_post_model import Api

OUTPUT_DIR = Path('docs/seed-extracted/POCUS workbook_xlsx_xml')
INSTANCE_URL = 'https://dev-dhis2.seedglobalhealth.org'

TARGETS = {
    'dataElements': [
        'UU1DatgAJTn','Ryi8GxT6GOP','SlfoyUw1AKK','ykMSX6R2akz','rrssrDQ8KC0','BVvqcw1caJl','jKxQpw5Cj7t',
        'PpIDauMRg4j','p0A0SFcicat','uD1qEUDuxUJ'
    ],
    'programIndicators': ['vgEm9JDy1P5'],
    'eventCharts': ['Re8yXWY5Pku'],
}
OBJECT_CONFIG = {
    'dataElements': {'endpoint': 'dataElements', 'share_type': 'dataElement', 'fields': ['name', 'shortName', 'formName']},
    'programIndicators': {'endpoint': 'programIndicators', 'share_type': 'programIndicator', 'fields': ['name', 'shortName']},
    'eventCharts': {'endpoint': 'eventCharts', 'share_type': 'eventChart', 'fields': ['name']},
}
COMMON_DROP_KEYS = {
    'href','access','displayName','displayFormName','displayShortName','displayDescription','displayNumeratorDescription',
    'displayDenominatorDescription','displayLastUpdated','displayCreated','favorite','favorites','interpretations','translations',
    'created','lastUpdated','createdBy','lastUpdatedBy','lastUpdatedAtClient','attributeValues','sharing',
}


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding='utf-8')


def scrub(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: scrub(v) for k, v in value.items() if k not in COMMON_DROP_KEYS}
    if isinstance(value, list):
        return [scrub(v) for v in value]
    return value


def replace_pocus(value: str) -> str:
    return value.replace('POCUS', 'POC') if isinstance(value, str) else value


def main() -> int:
    config = json.loads(Path('config.json').read_text(encoding='utf-8'))
    api = Api(os.getenv('QA_DHIS2_URL', config.get('base_url', '')), os.getenv('QA_DHIS2_USERNAME', config.get('username', '')), os.getenv('QA_DHIS2_PASSWORD', config.get('password', '')), timeout=30)
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    backup: dict[str, list[dict[str, Any]]] = {}
    for object_type, ids in TARGETS.items():
        cfg = OBJECT_CONFIG[object_type]
        backup[object_type] = []
        for object_id in ids:
            status, obj = api.get(f"{cfg['endpoint']}/{object_id}.json")
            if status != 200:
                raise SystemExit(f'Backup GET failed for {object_type}/{object_id}: HTTP {status}')
            share_status, share = api.get(f"sharing?type={cfg['share_type']}&id={object_id}")
            if share_status != 200:
                raise SystemExit(f'Sharing backup failed for {object_type}/{object_id}: HTTP {share_status}')
            changes = {}
            for field in cfg['fields']:
                value = obj.get(field)
                if isinstance(value, str) and 'POCUS' in value:
                    changes[field] = {'from': value, 'to': replace_pocus(value)}
            backup[object_type].append({'id': object_id, 'object': obj, 'sharing': share, 'changes': changes})

    backup_path = OUTPUT_DIR / f'remaining_pocus_text_backup_{stamp}.json'
    write_json(backup_path, backup)
    print(f'Wrote backup: {backup_path}', flush=True)

    apply_rows = []
    for object_type, rows in backup.items():
        cfg = OBJECT_CONFIG[object_type]
        for row in rows:
            payload = scrub(deepcopy(row['object']))
            for field, change in row['changes'].items():
                payload[field] = change['to']
            status, resp = api.put(f"{cfg['endpoint']}/{row['id']}", payload)
            if status not in {200, 204}:
                raise SystemExit(f'Update failed for {object_type}/{row['id']}: HTTP {status} {resp}')
            share_status, share_resp = api.post(f"sharing?type={cfg['share_type']}&id={row['id']}", {'object': row['sharing']['object']})
            if share_status not in {200, 204}:
                raise SystemExit(f'Sharing restore failed for {object_type}/{row['id']}: HTTP {share_status} {share_resp}')
            apply_rows.append({'objectType': object_type, 'id': row['id'], 'changes': row['changes'], 'status': status, 'sharingStatus': share_status})

    apply_path = OUTPUT_DIR / f'remaining_pocus_text_apply_{stamp}.json'
    write_json(apply_path, {'timestamp_utc': stamp, 'results': apply_rows})
    print(f'Wrote apply: {apply_path}', flush=True)

    verification: dict[str, list[dict[str, Any]]] = {}
    for object_type, rows in backup.items():
        cfg = OBJECT_CONFIG[object_type]
        verification[object_type] = []
        for row in rows:
            status, obj = api.get(f"{cfg['endpoint']}/{row['id']}.json")
            share_status, share = api.get(f"sharing?type={cfg['share_type']}&id={row['id']}")
            if status != 200 or share_status != 200:
                raise SystemExit(f'Verification failed for {object_type}/{row['id']}: object HTTP {status}, sharing HTTP {share_status}')
            fields = {}
            for field, change in row['changes'].items():
                fields[field] = {'expected': change['to'], 'actual': obj.get(field), 'ok': obj.get(field) == change['to']}
            if not all(item['ok'] for item in fields.values()):
                raise SystemExit(f'Field verification failed for {object_type}/{row['id']}: {fields}')
            verification[object_type].append({'id': row['id'], 'fields': fields, 'sharing': share.get('object', {})})

    readback_path = OUTPUT_DIR / f'remaining_pocus_text_readback_{stamp}.json'
    write_json(readback_path, {'timestamp_utc': stamp, 'verification': verification})
    print(f'Wrote readback: {readback_path}', flush=True)

    accountability = {
        'timestamp_utc': stamp,
        'instance_url': INSTANCE_URL,
        'object_types_touched': sorted(TARGETS.keys()),
        'object_ids_touched': TARGETS,
        'backup_artifact': str(backup_path),
        'apply_artifact': str(apply_path),
        'readback_artifact': str(readback_path),
        'mutation_summary': {k: len(v) for k, v in TARGETS.items()},
        'verification_summary': {k: len(v) for k, v in verification.items()},
        'sharing_verification_summary': {k: all('publicAccess' in row['sharing'] for row in rows) for k, rows in verification.items()},
        'protected_surfaces_touched': True,
        'protected_surface_scope': ['question wording in formName', 'visible data-element names', 'indicator title text', 'event-chart title text'],
        'user_approval_obtained': True,
    }
    accountability_path = OUTPUT_DIR / f'remaining_pocus_text_accountability_{stamp}.json'
    write_json(accountability_path, accountability)
    print(f'Wrote accountability: {accountability_path}', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
