#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from enhance_tracker_pre_post_model import Api

OUTPUT_DIR = Path('docs/seed-extracted/POCUS workbook_xlsx_xml')
COMMON_DROP_KEYS = {
    'href', 'access', 'displayName', 'displayFormName', 'displayShortName', 'displayDescription', 'displayNumeratorDescription',
    'displayDenominatorDescription', 'displayLastUpdated', 'displayCreated', 'favorite', 'favorites', 'interpretations', 'translations',
    'created', 'lastUpdated', 'createdBy', 'lastUpdatedBy', 'lastUpdatedAtClient', 'attributeValues', 'sharing',
}

CONFIG = {
    'programStages': {'endpoint': 'programStages', 'share_type': 'programStage', 'fields': ['name']},
    'dataElements': {'endpoint': 'dataElements', 'share_type': 'dataElement', 'fields': ['name', 'shortName', 'formName']},
}


def scrub(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: scrub(v) for k, v in value.items() if k not in COMMON_DROP_KEYS}
    if isinstance(value, list):
        return [scrub(v) for v in value]
    return value


def rename_text(value: str) -> str:
    if value == 'POCUS':
        return 'POC'
    updated = re.sub(r'POCUS(?= - )', 'POC', value)
    if updated.startswith('POCUS '):
        updated = 'POC ' + updated[len('POCUS '):]
    return updated


def main() -> int:
    config = json.loads(Path('config.json').read_text())
    api = Api(os.getenv('QA_DHIS2_URL', config.get('base_url','')), os.getenv('QA_DHIS2_USERNAME', config.get('username','')), os.getenv('QA_DHIS2_PASSWORD', config.get('password','')), timeout=30)
    backup_path = sorted(OUTPUT_DIR.glob('pocus_to_poc_live_backup_*.json'))[-1]
    backup = json.loads(backup_path.read_text())
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    results = []
    verification = {}

    for object_type in ['programStages', 'dataElements']:
        print(f'Continuing {object_type}', flush=True)
        cfg = CONFIG[object_type]
        verification[object_type] = []
        for row in backup.get(object_type, []):
            object_id = row['id']
            payload = scrub(deepcopy(row['object']))
            if object_type == 'programStages':
                status_cur, cur = api.get(f"programStages/{object_id}.json?fields=id,name,program[id],programStageDataElements[dataElement[id]]")
                if status_cur != 200:
                    raise SystemExit(f'Failed to fetch current stage {object_id}: HTTP {status_cur}')
                payload['program'] = cur.get('program') or {'id': None}
            changes = {}
            for field in cfg['fields']:
                value = payload.get(field)
                if isinstance(value, str):
                    updated = rename_text(value)
                    if updated != value:
                        payload[field] = updated
                        changes[field] = {'from': value, 'to': updated}
            if not changes:
                continue
            status, resp = api.put(f"{cfg['endpoint']}/{object_id}", payload)
            if status not in {200, 204}:
                raise SystemExit(f'{object_type}/{object_id} update failed: HTTP {status} {resp}')
            sharing = row.get('sharing', {})
            if isinstance(sharing, dict) and 'object' in sharing:
                share_status, share_resp = api.post(f"sharing?type={cfg['share_type']}&id={object_id}", {'object': sharing['object']})
                if share_status not in {200, 204}:
                    raise SystemExit(f'{object_type}/{object_id} sharing restore failed: HTTP {share_status} {share_resp}')
            status_v, obj = api.get(f"{cfg['endpoint']}/{object_id}.json")
            if status_v != 200:
                raise SystemExit(f'{object_type}/{object_id} verification GET failed: HTTP {status_v}')
            fields = {field: {'expected': change['to'], 'actual': obj.get(field), 'ok': obj.get(field) == change['to']} for field, change in changes.items()}
            if not all(item['ok'] for item in fields.values()):
                raise SystemExit(f'{object_type}/{object_id} verification failed: {fields}')
            if object_type == 'programStages':
                status_psde, stage = api.get(f"programStages/{object_id}.json?fields=id,name,program[id],programStageDataElements[dataElement[id]]")
                psde_count = len(stage.get('programStageDataElements', [])) if status_psde == 200 else None
                fields['programStageDataElements'] = {'actualCount': psde_count}
            verification[object_type].append({'id': object_id, 'fields': fields})
            results.append({'objectType': object_type, 'id': object_id, 'changes': changes})

    apply_path = OUTPUT_DIR / f'pocus_to_poc_live_continue_apply_{stamp}.json'
    readback_path = OUTPUT_DIR / f'pocus_to_poc_live_continue_readback_{stamp}.json'
    apply_path.write_text(json.dumps({'timestamp_utc': stamp, 'results': results}, indent=2), encoding='utf-8')
    readback_path.write_text(json.dumps({'timestamp_utc': stamp, 'verification': verification}, indent=2), encoding='utf-8')
    print(f'Wrote apply: {apply_path}', flush=True)
    print(f'Wrote readback: {readback_path}', flush=True)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
