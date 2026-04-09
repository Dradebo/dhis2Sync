#!/usr/bin/env python3
import base64
import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path('/Users/sean/Documents/GitHub/dhis2Sync')
OUT = ROOT / 'docs/seed-extracted/POCUS workbook_xlsx_xml'
ENV = ROOT / '.env.qa'

TRACKER_PROGRAM = 'l2ID8Y8XC3M'
TEST_STAGE = 'PKSwRZ8G4B6'
OSCE_STAGE = 'ZqHWdbIE9f5'
TEST_SELECTOR = 'EdIWABOG6de'

PRE_TEST_DES = [
    'AHuMaKKhez8', 'QmNzObupIn1', 'uqKtqWs55rj', 'Yu8CodahFMn', 'gXm3hAhJuL1',
    'G203pdKy1Hq', 'GcxBUorY0ju', 'dUt8rh8V7YP', 'yTVOlcI4j7J', 'Ga2AQNKz3Wy',
]
POST_TEST_DES = [
    'UgVFVyDJcKk', 'vDdzgEPBzt0', 'kQpda0s7ZBW', 'GnsHwu4wnXq', 'ypYu1g25aZF',
    'CK0EHBbMaX1', 'wOdsKuJXsSd', 'kVsC2ou7Ujg', 'gcAwhuAbYqa', 'CBOEKMU0KvX',
]
CORRECT_ANSWERS = ['1', '1', '3', '2', '2', '1', '3', '1', '1', '5']
OSCE_DES = [
    'HI6eScfUW4E', 'NN145Rb0kk6', 'WuIorkr3xtI', 'KHzGaRgmgMf', 'nGK1h39c5pF',
    'S4nOKkPO3gt', 'jBKNlDjFR5z', 'D1I6ylyJ7fm', 'viVxP3PCaa1', 'v3aDWtmOelT',
    'G3URMq2VXBC', 'F7P1A9dIC93', 'uR121g9mbss',
]


def load_env(path):
    values = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        values[key] = value.strip().strip('"').strip("'")
    return values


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


def api_post(path, payload):
    api_base = BASE if BASE.endswith('/api') else BASE + '/api'
    url = f"{api_base}/{path.lstrip('/')}"
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), method='POST')
    req.add_header('Authorization', f'Basic {AUTH}')
    req.add_header('Accept', 'application/json')
    req.add_header('Content-Type', 'application/json')
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode())


def stage_de(stage_id, de_id):
    return f'#{{{stage_id}.{de_id}}}'


def option_is(stage_id, de_id, expected):
    return f"if({stage_de(stage_id, de_id)} == '{expected}',1,0)"


def build_test_score_expr(de_ids):
    parts = [option_is(TEST_STAGE, de_id, answer) for de_id, answer in zip(de_ids, CORRECT_ANSWERS)]
    return '(' + ' + '.join(parts) + ')'


PRE_SCORE_EXPR = build_test_score_expr(PRE_TEST_DES)
POST_SCORE_EXPR = build_test_score_expr(POST_TEST_DES)
OSCE_SCORE_EXPR = '(' + ' + '.join(stage_de(OSCE_STAGE, de_id) for de_id in OSCE_DES) + ')'

INDICATORS = [
    {
        'name': 'POC - Tracker - Pre-test mean score',
        'shortName': 'POC pre-test mean',
        'code': 'POC_PI_TRACKER_PRETEST_MEAN_SCORE',
        'description': 'Average number of correct answers on the 10-question pre-test.',
        'analyticsType': 'EVENT',
        'aggregationType': 'AVERAGE',
        'expression': PRE_SCORE_EXPR,
        'filter': f"d2:hasValue({stage_de(TEST_STAGE, TEST_SELECTOR)}) && {stage_de(TEST_STAGE, TEST_SELECTOR)} == 'Pre-test'",
    },
    {
        'name': 'POC - Tracker - Pre-test score percentage',
        'shortName': 'POC pre-test %',
        'code': 'POC_PI_TRACKER_PRETEST_SCORE_PERCENT',
        'description': 'Average pre-test score expressed as a percentage of the maximum score.',
        'analyticsType': 'EVENT',
        'aggregationType': 'AVERAGE',
        'expression': f'({PRE_SCORE_EXPR}/10)*100',
        'filter': f"d2:hasValue({stage_de(TEST_STAGE, TEST_SELECTOR)}) && {stage_de(TEST_STAGE, TEST_SELECTOR)} == 'Pre-test'",
    },
    {
        'name': 'POC - Tracker - Post-test mean score',
        'shortName': 'POC post-test mean',
        'code': 'POC_PI_TRACKER_POSTTEST_MEAN_SCORE',
        'description': 'Average number of correct answers on the 10-question post-test.',
        'analyticsType': 'EVENT',
        'aggregationType': 'AVERAGE',
        'expression': POST_SCORE_EXPR,
        'filter': f"d2:hasValue({stage_de(TEST_STAGE, TEST_SELECTOR)}) && {stage_de(TEST_STAGE, TEST_SELECTOR)} == 'Post test'",
    },
    {
        'name': 'POC - Tracker - Post-test score percentage',
        'shortName': 'POC post-test %',
        'code': 'POC_PI_TRACKER_POSTTEST_SCORE_PERCENT',
        'description': 'Average post-test score expressed as a percentage of the maximum score.',
        'analyticsType': 'EVENT',
        'aggregationType': 'AVERAGE',
        'expression': f'({POST_SCORE_EXPR}/10)*100',
        'filter': f"d2:hasValue({stage_de(TEST_STAGE, TEST_SELECTOR)}) && {stage_de(TEST_STAGE, TEST_SELECTOR)} == 'Post test'",
    },
    {
        'name': 'POC - Tracker - OSCE pass rate',
        'shortName': 'POC OSCE pass %',
        'code': 'POC_PI_TRACKER_OSCE_PASS_RATE',
        'description': 'Percentage of OSCE events meeting the 70 percent pass threshold.',
        'analyticsType': 'EVENT',
        'aggregationType': 'AVERAGE',
        'expression': f'if((({OSCE_SCORE_EXPR})/26)*100 >= 70,100,0)',
        'filter': f'd2:hasValue({stage_de(OSCE_STAGE, OSCE_DES[0])})',
    },
]


def backup_existing():
    data = api_get('programIndicators', {
        'paging': 'false',
        'filter': f'program.id:eq:{TRACKER_PROGRAM}',
        'fields': '*'
    })
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    path = OUT / f'tracker_programIndicators_backup_pre_create_{stamp}.json'
    path.write_text(json.dumps(data, indent=2))
    return path


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    backup_path = backup_existing()
    existing = api_get('programIndicators', {'paging': 'false', 'fields': 'id,name,code'}).get('programIndicators', [])
    existing_by_code = {item.get('code'): item for item in existing if item.get('code')}
    plan = []
    for item in INDICATORS:
        found = existing_by_code.get(item['code'])
        if found:
            plan.append({'action': 'exists', 'code': item['code'], 'id': found['id'], 'name': found['name']})
            continue
        payload = {
            'name': item['name'],
            'shortName': item['shortName'],
            'code': item['code'],
            'description': item['description'],
            'program': {'id': TRACKER_PROGRAM},
            'analyticsType': item['analyticsType'],
            'aggregationType': item['aggregationType'],
            'expression': item['expression'],
            'filter': item['filter'],
        }
        result = api_post('programIndicators', payload)
        plan.append({'action': 'created', 'code': item['code'], 'response': result.get('response', result)})
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    out_path = OUT / f'tracker_program_indicator_create_{stamp}.json'
    out_path.write_text(json.dumps({'backup': str(backup_path), 'plan': plan}, indent=2))
    print(out_path)


if __name__ == '__main__':
    main()
