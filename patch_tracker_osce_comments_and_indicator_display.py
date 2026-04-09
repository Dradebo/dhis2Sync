#!/usr/bin/env python3
import base64
import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import rebuild_tracker_forms as forms

ROOT = Path('/Users/sean/Documents/GitHub/dhis2Sync')
OUT = ROOT / 'docs/seed-extracted/POCUS workbook_xlsx_xml'
ENV = ROOT / '.env.qa'

TRACKER_PROGRAM = 'l2ID8Y8XC3M'
TEST_STAGE = 'PKSwRZ8G4B6'
OSCE_STAGE = 'ZqHWdbIE9f5'
OSCE_FORM_ID = 'yQkP5ABjk4U'
DEFAULT_CATEGORY_COMBO = 'bjDvmb4bfuf'

COMMENT_DES = [
    {
        'code': 'POC_DE_OSCE_IMAGE_OPTIMIZATION_COMMENTS',
        'name': 'POC - OSCE - Image optimization comments',
        'shortName': 'OSCE image comments',
        'sortOrder': 4,
    },
    {
        'code': 'POC_DE_OSCE_OVERVIEW_FETAL_NUMBER_COMMENTS',
        'name': 'POC - OSCE - Overview scan/fetal number comments',
        'shortName': 'OSCE overview comments',
        'sortOrder': 7,
    },
    {
        'code': 'POC_DE_OSCE_FETAL_PRESENTATION_COMMENTS',
        'name': 'POC - OSCE - Fetal presentation comments',
        'shortName': 'OSCE presentation comments',
        'sortOrder': 10,
    },
    {
        'code': 'POC_DE_OSCE_FETAL_HEART_RATE_COMMENTS',
        'name': 'POC - OSCE - Fetal heart rate comments',
        'shortName': 'OSCE FHR comments',
        'sortOrder': 13,
    },
    {
        'code': 'POC_DE_OSCE_PLACENTAL_LOCATION_COMMENTS',
        'name': 'POC - OSCE - Placental location comments',
        'shortName': 'OSCE placenta comments',
        'sortOrder': 16,
    },
    {
        'code': 'POC_DE_OSCE_AMNIOTIC_FLUID_COMMENTS',
        'name': 'POC - OSCE - Amniotic fluid assessment comments',
        'shortName': 'OSCE fluid comments',
        'sortOrder': 19,
    },
    {
        'code': 'POC_DE_OSCE_FINAL_COMMENTS',
        'name': 'POC - OSCE - Final comments',
        'shortName': 'OSCE final comments',
        'sortOrder': 20,
    },
]

OSCE_ORDER = [
    'HI6eScfUW4E',
    'NN145Rb0kk6',
    'WuIorkr3xtI',
    'POC_DE_OSCE_IMAGE_OPTIMIZATION_COMMENTS',
    'S4nOKkPO3gt',
    'nGK1h39c5pF',
    'POC_DE_OSCE_OVERVIEW_FETAL_NUMBER_COMMENTS',
    'KHzGaRgmgMf',
    'jBKNlDjFR5z',
    'POC_DE_OSCE_FETAL_PRESENTATION_COMMENTS',
    'D1I6ylyJ7fm',
    'viVxP3PCaa1',
    'POC_DE_OSCE_FETAL_HEART_RATE_COMMENTS',
    'F7P1A9dIC93',
    'uR121g9mbss',
    'POC_DE_OSCE_PLACENTAL_LOCATION_COMMENTS',
    'G3URMq2VXBC',
    'v3aDWtmOelT',
    'POC_DE_OSCE_AMNIOTIC_FLUID_COMMENTS',
    'POC_DE_OSCE_FINAL_COMMENTS',
]

INDICATOR_STAGE_MAP = {
    'POC_PI_TRACKER_PRETEST_COUNT': TEST_STAGE,
    'POC_PI_TRACKER_PRETEST_MEAN_SCORE': TEST_STAGE,
    'POC_PI_TRACKER_PRETEST_SCORE_PERCENT': TEST_STAGE,
    'POC_PI_TRACKER_POSTTEST_COUNT': TEST_STAGE,
    'POC_PI_TRACKER_POSTTEST_MEAN_SCORE': TEST_STAGE,
    'POC_PI_TRACKER_POSTTEST_SCORE_PERCENT': TEST_STAGE,
    'POC_PI_TRACKER_OSCE_COUNT': OSCE_STAGE,
    'POC_PI_TRACKER_OSCE_MEAN_SCORE': OSCE_STAGE,
    'POC_PI_TRACKER_OSCE_SCORE_PERCENT': OSCE_STAGE,
    'POC_PI_TRACKER_OSCE_PASS_RATE': OSCE_STAGE,
}


def load_env(path):
    env = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        env[key] = value.strip().strip('"').strip("'")
    return env


ENVV = load_env(ENV)
BASE = ENVV['QA_DHIS2_URL'].rstrip('/')
AUTH = base64.b64encode(f"{ENVV['QA_DHIS2_USERNAME']}:{ENVV['QA_DHIS2_PASSWORD']}".encode()).decode()


def api_get(path, params=None):
    api_base = BASE if BASE.endswith('/api') else BASE + '/api'
    url = f"{api_base}/{path.lstrip('/')}"
    if params:
        url += '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url)
    req.add_header('Authorization', f'Basic {AUTH}')
    req.add_header('Accept', 'application/json')
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode())


def api_post_metadata(payload, import_strategy='UPDATE', merge_mode='MERGE'):
    api_base = BASE if BASE.endswith('/api') else BASE + '/api'
    url = f"{api_base}/metadata?importStrategy={import_strategy}&mergeMode={merge_mode}"
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), method='POST')
    req.add_header('Authorization', f'Basic {AUTH}')
    req.add_header('Accept', 'application/json')
    req.add_header('Content-Type', 'application/json')
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode())


def timestamp():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')


def backup_json(stem, data):
    path = OUT / f'{stem}_{timestamp()}.json'
    path.write_text(json.dumps(data, indent=2))
    return path


def ensure_comment_des():
    existing = api_get('dataElements', {
        'paging': 'false',
        'filter': 'code:in:[' + ','.join(item['code'] for item in COMMENT_DES) + ']',
        'fields': 'id,name,code'
    }).get('dataElements', [])
    existing_by_code = {item['code']: item for item in existing}
    missing = [item for item in COMMENT_DES if item['code'] not in existing_by_code]
    if missing:
        payload = {
            'dataElements': [
                {
                    'name': item['name'],
                    'shortName': item['shortName'],
                    'code': item['code'],
                    'valueType': 'LONG_TEXT',
                    'aggregationType': 'NONE',
                    'domainType': 'TRACKER',
                    'categoryCombo': {'id': DEFAULT_CATEGORY_COMBO},
                }
                for item in missing
            ]
        }
        api_post_metadata(payload, import_strategy='CREATE', merge_mode='MERGE')
        existing = api_get('dataElements', {
            'paging': 'false',
            'filter': 'code:in:[' + ','.join(item['code'] for item in COMMENT_DES) + ']',
            'fields': 'id,name,code'
        }).get('dataElements', [])
        existing_by_code = {item['code']: item for item in existing}
    return existing_by_code


def update_osce_stage(comment_de_by_code):
    stage = api_get(f'programStages/{OSCE_STAGE}.json', {
        'fields': 'id,name,program[id,name],dataEntryForm[id,name],programStageDataElements[id,sortOrder,compulsory,allowFutureDate,dataElement[id,name,code]]'
    })
    stage_backup = backup_json('tracker_osceStage_backup_pre_comments', stage)
    existing_rows = stage['programStageDataElements']
    by_key = {}
    for row in existing_rows:
        by_key[row['dataElement']['id']] = row
        code = row['dataElement'].get('code')
        if code:
            by_key[code] = row
    for code, item in comment_de_by_code.items():
        by_key[code] = {'dataElement': {'id': item['id'], 'code': code}}
    desired = []
    for index, key in enumerate(OSCE_ORDER, start=1):
        row = by_key[key]
        payload_row = {
            'sortOrder': index,
            'compulsory': row.get('compulsory', False),
            'allowFutureDate': row.get('allowFutureDate', False),
            'dataElement': {'id': row['dataElement']['id']},
        }
        if row.get('id'):
            payload_row['id'] = row['id']
        desired.append(payload_row)
    stage_payload = {
        'id': OSCE_STAGE,
        'name': stage['name'],
        'program': {'id': stage['program']['id']},
        'programStageDataElements': desired,
    }
    if stage.get('dataEntryForm'):
        stage_payload['dataEntryForm'] = {'id': stage['dataEntryForm']['id']}
    payload = {'programStages': [stage_payload]}
    result = api_post_metadata(payload, import_strategy='UPDATE', merge_mode='REPLACE')
    return stage_backup, result


def update_osce_form():
    form_backup = backup_json(
        'tracker_osce_form_backup_pre_comments',
        api_get(f'dataEntryForms/{OSCE_FORM_ID}.json', {'fields': 'id,name,htmlCode,lastUpdated,lastUpdatedBy'})
    )
    stage = forms.fetch_stage(OSCE_STAGE)
    html = forms.build_osce_form(stage)
    (OUT / f'tracker_osce_form_with_comments_{timestamp()}.html').write_text(html)
    payload = {'dataEntryForms': [{'id': OSCE_FORM_ID, 'name': 'POC - Form - OSCE Evaluation', 'htmlCode': html}]}
    result = api_post_metadata(payload, import_strategy='UPDATE', merge_mode='MERGE')
    return form_backup, result


def update_indicator_display():
    current = api_get('programIndicators', {
        'paging': 'false',
        'filter': f'program.id:eq:{TRACKER_PROGRAM}',
        'fields': '*'
    })
    backup = backup_json('tracker_programIndicators_backup_pre_display', current)
    updates = []
    for item in current.get('programIndicators', []):
        stage_id = INDICATOR_STAGE_MAP.get(item.get('code'))
        if not stage_id:
            continue
        update = {
            'id': item['id'],
            'name': item['name'],
            'shortName': item['shortName'],
            'program': {'id': item['program']['id']},
            'displayInForm': True,
        }
        if item.get('code'):
            update['code'] = item['code']
        if item.get('description'):
            update['description'] = item['description']
        if item.get('analyticsType'):
            update['analyticsType'] = item['analyticsType']
        if item.get('aggregationType'):
            update['aggregationType'] = item['aggregationType']
        if item.get('expression'):
            update['expression'] = item['expression']
        if item.get('filter'):
            update['filter'] = item['filter']
        update['programStage'] = {'id': stage_id}
        updates.append(update)
    result = api_post_metadata({'programIndicators': updates}, import_strategy='UPDATE', merge_mode='MERGE')
    return backup, result


def verify(comment_de_by_code):
    stage = api_get(f'programStages/{OSCE_STAGE}.json', {
        'fields': 'id,name,programStageDataElements[sortOrder,dataElement[id,name,code]]'
    })
    form = api_get(f'dataEntryForms/{OSCE_FORM_ID}.json', {'fields': 'id,name,htmlCode,lastUpdated'})
    indicators = api_get('programIndicators', {
        'paging': 'false',
        'filter': f'program.id:eq:{TRACKER_PROGRAM}',
        'fields': 'id,name,code,displayInForm,programStage[id,name]'
    }).get('programIndicators', [])
    stage_codes = [row['dataElement'].get('code') for row in stage['programStageDataElements']]
    html_code = form['htmlCode']
    return {
        'stageLastCount': len(stage['programStageDataElements']),
        'commentCodesPresentInStage': {code: code in stage_codes for code in comment_de_by_code},
        'formLastUpdated': form['lastUpdated'],
        'formChecks': {
            'sectionCommentsLabelPresent': 'Comments' in html_code,
            'finalCommentsHeadingPresent': 'Final Comments' in html_code,
            'textareaPresent': '<textarea' in html_code,
        },
        'indicatorChecks': {
            item['code']: {
                'displayInForm': item.get('displayInForm'),
                'programStage': item.get('programStage', {}).get('id'),
            }
            for item in indicators if item.get('code') in INDICATOR_STAGE_MAP
        },
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    comment_de_by_code = ensure_comment_des()
    stage_backup, stage_result = update_osce_stage(comment_de_by_code)
    form_backup, form_result = update_osce_form()
    indicator_backup, indicator_result = update_indicator_display()
    verification = verify(comment_de_by_code)
    result_path = OUT / f'tracker_osce_comments_and_indicator_display_result_{timestamp()}.json'
    result_path.write_text(json.dumps({
        'stageBackup': str(stage_backup),
        'formBackup': str(form_backup),
        'indicatorBackup': str(indicator_backup),
        'stageResult': stage_result,
        'formResult': form_result,
        'indicatorResult': indicator_result,
        'verification': verification,
    }, indent=2))
    print(result_path)


if __name__ == '__main__':
    main()
