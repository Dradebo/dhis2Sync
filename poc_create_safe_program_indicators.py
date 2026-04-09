#!/usr/bin/env python3
import argparse
import base64
import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OUT_DIR = Path('docs/seed-extracted/POCUS workbook_xlsx_xml')

COURSE_PROGRAM = 'vIlDkm2XZ47'
COURSE_STAGE = 'IbTUtwOtAv9'
COURSE_DES = [
    'kRroHkwRffs','Nmo0PLbBXhl','n2M6fZwbTRW','PH6ADpcukNw','h76RXkPwezP','YPdgusvbDuF',
    'F8Bq0Oq2Oc1','JjQUjA2e3lB','DqKjZpcHX8z','VUCeNwCVNvT','d1o8Qkv0m8B','dpa3ZbBK9Ke'
]

TRACKER_PROGRAM = 'l2ID8Y8XC3M'
TEST_STAGE = 'PKSwRZ8G4B6'
OSCE_STAGE = 'ZqHWdbIE9f5'
TEST_SELECTOR = 'EdIWABOG6de'
OSCE_DES = [
    'HI6eScfUW4E','NN145Rb0kk6','WuIorkr3xtI','KHzGaRgmgMf','nGK1h39c5pF','S4nOKkPO3gt',
    'jBKNlDjFR5z','D1I6ylyJ7fm','viVxP3PCaa1','v3aDWtmOelT','G3URMq2VXBC','F7P1A9dIC93','uR121g9mbss'
]

IPDCF_PROGRAM = 'sRT2req8SUi'
IPDCF_STAGE = 'tT75nSXNpoz'
IPDCF_SCAN_COUNT = 'qbduZoODxGZ'

QLM_PROGRAM = 'ZAoGcrlSMJ8'
QLP_PROGRAM = 'UbTzr1GOEvp'
QMW_PROGRAM = 'qd0vN0vV8G1'
QPT_PROGRAM = 'fkKwvjpL9lL'


def stage_de(stage, de):
    return f'#{{{stage}.{de}}}'


def sum_expr(stage, de_ids):
    return '(' + ' + '.join(stage_de(stage, de) for de in de_ids) + ')'


INDICATORS = [
    {
        'name': 'POC - Course Assessment - Response volume',
        'shortName': 'POC course responses',
        'code': 'POC_PI_COURSE_RESPONSE_VOLUME',
        'program': COURSE_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'COUNT',
        'expression': 'V{event_count}',
        'description': 'Count of submitted course assessment events.',
    },
    {
        'name': 'POC - Course Assessment - Mean score',
        'shortName': 'POC course mean score',
        'code': 'POC_PI_COURSE_MEAN_SCORE',
        'program': COURSE_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'AVERAGE',
        'expression': f'{sum_expr(COURSE_STAGE, COURSE_DES)}/12',
        'description': 'Average course assessment score across the 12 integer questions.',
    },
    {
        'name': 'POC - Course Assessment - Mean score percentage',
        'shortName': 'POC course score %',
        'code': 'POC_PI_COURSE_MEAN_SCORE_PERCENT',
        'program': COURSE_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'AVERAGE',
        'expression': f'({sum_expr(COURSE_STAGE, COURSE_DES)}/60)*100',
        'description': 'Average course assessment score expressed as a percentage of the maximum possible score.',
    },
    {
        'name': 'POC - Tracker - Pre-test submissions',
        'shortName': 'POC pre-test submissions',
        'code': 'POC_PI_TRACKER_PRETEST_COUNT',
        'program': TRACKER_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'COUNT',
        'expression': 'V{event_count}',
        'filter': f"d2:hasValue({stage_de(TEST_STAGE, TEST_SELECTOR)}) && {stage_de(TEST_STAGE, TEST_SELECTOR)} == 'Pre-test'",
        'description': 'Count of tracker test events marked as pre-test.',
    },
    {
        'name': 'POC - Tracker - Post-test submissions',
        'shortName': 'POC post-test submissions',
        'code': 'POC_PI_TRACKER_POSTTEST_COUNT',
        'program': TRACKER_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'COUNT',
        'expression': 'V{event_count}',
        'filter': f"d2:hasValue({stage_de(TEST_STAGE, TEST_SELECTOR)}) && {stage_de(TEST_STAGE, TEST_SELECTOR)} == 'Post test'",
        'description': 'Count of tracker test events marked as post test.',
    },
    {
        'name': 'POC - Tracker - OSCE evaluation count',
        'shortName': 'POC OSCE count',
        'code': 'POC_PI_TRACKER_OSCE_COUNT',
        'program': TRACKER_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'COUNT',
        'expression': 'V{event_count}',
        'filter': f'd2:hasValue({stage_de(OSCE_STAGE, OSCE_DES[0])})',
        'description': 'Count of completed OSCE evaluation events.',
    },
    {
        'name': 'POC - Tracker - OSCE mean score',
        'shortName': 'POC OSCE mean score',
        'code': 'POC_PI_TRACKER_OSCE_MEAN_SCORE',
        'program': TRACKER_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'AVERAGE',
        'expression': f'{sum_expr(OSCE_STAGE, OSCE_DES)}/13',
        'description': 'Average OSCE score across the 13 rubric criteria coded 0, 1, or 2.',
    },
    {
        'name': 'POC - Tracker - OSCE score percentage',
        'shortName': 'POC OSCE score %',
        'code': 'POC_PI_TRACKER_OSCE_SCORE_PERCENT',
        'program': TRACKER_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'AVERAGE',
        'expression': f'({sum_expr(OSCE_STAGE, OSCE_DES)}/26)*100',
        'description': 'Average OSCE score as a percentage of the maximum possible score.',
    },
    {
        'name': 'POC - IPDCF - Reviewed records',
        'shortName': 'POC IPDCF records',
        'code': 'POC_PI_IPDCF_REVIEWED_RECORDS',
        'program': IPDCF_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'COUNT',
        'expression': 'V{event_count}',
        'description': 'Count of individual patient record review events.',
    },
    {
        'name': 'POC - IPDCF - Mean scans per reviewed record',
        'shortName': 'POC IPDCF mean scans',
        'code': 'POC_PI_IPDCF_MEAN_SCANS',
        'program': IPDCF_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'AVERAGE',
        'expression': stage_de(IPDCF_STAGE, IPDCF_SCAN_COUNT),
        'description': 'Average number of ultrasound scans captured per reviewed record.',
    },
    {
        'name': 'POC - IPDCF - Records with ultrasound use',
        'shortName': 'POC IPDCF records with US',
        'code': 'POC_PI_IPDCF_RECORDS_WITH_US',
        'program': IPDCF_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'COUNT',
        'expression': 'V{event_count}',
        'filter': f'd2:hasValue({stage_de(IPDCF_STAGE, IPDCF_SCAN_COUNT)}) && {stage_de(IPDCF_STAGE, IPDCF_SCAN_COUNT)} > 0',
        'description': 'Count of reviewed records with at least one ultrasound scan captured.',
    },
    {
        'name': 'POC - Qualitative Midwife Survey - Response volume',
        'shortName': 'POC QL midwife responses',
        'code': 'POC_PI_QLM_RESPONSE_VOLUME',
        'program': QLM_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'COUNT',
        'expression': 'V{event_count}',
        'description': 'Count of qualitative midwife survey responses.',
    },
    {
        'name': 'POC - Qualitative Patient Survey - Response volume',
        'shortName': 'POC QL patient responses',
        'code': 'POC_PI_QLP_RESPONSE_VOLUME',
        'program': QLP_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'COUNT',
        'expression': 'V{event_count}',
        'description': 'Count of qualitative patient survey responses.',
    },
    {
        'name': 'POC - Quantitative Midwife Survey - Response volume',
        'shortName': 'POC QT midwife responses',
        'code': 'POC_PI_QMW_RESPONSE_VOLUME',
        'program': QMW_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'COUNT',
        'expression': 'V{event_count}',
        'description': 'Count of quantitative midwife survey responses.',
    },
    {
        'name': 'POC - Quantitative Patient Survey - Response volume',
        'shortName': 'POC QT patient responses',
        'code': 'POC_PI_QPT_RESPONSE_VOLUME',
        'program': QPT_PROGRAM,
        'analyticsType': 'EVENT',
        'aggregationType': 'COUNT',
        'expression': 'V{event_count}',
        'description': 'Count of quantitative patient survey responses.',
    },
]


class Api:
    def __init__(self, base_url, username, password):
        self.base_url = base_url.rstrip('/')
        token = base64.b64encode(f'{username}:{password}'.encode()).decode()
        self.headers = {'Authorization': f'Basic {token}', 'Accept': 'application/json'}
        self.json_headers = {**self.headers, 'Content-Type': 'application/json'}

    def get(self, path, params=None):
        url = self.base_url + path
        if params:
            url += '?' + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers=self.headers)
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.load(resp)

    def post(self, path, payload):
        req = urllib.request.Request(
            self.base_url + path,
            data=json.dumps(payload).encode(),
            headers=self.json_headers,
            method='POST',
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.status, json.load(resp)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default='config.json')
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()

    cfg = json.load(open(args.config))
    api = Api(cfg['base_url'], cfg['username'], cfg['password'])

    existing = api.get('/programIndicators', {'fields': 'id,name,code', 'paging': 'false'}).get('programIndicators', [])
    existing_by_name = {x['name']: x for x in existing}
    existing_by_code = {x.get('code'): x for x in existing if x.get('code')}

    plan = []
    for item in INDICATORS:
        present = existing_by_name.get(item['name']) or existing_by_code.get(item['code'])
        if present:
            plan.append({'action': 'exists', 'name': item['name'], 'id': present['id']})
            continue

        payload = {
            'name': item['name'],
            'shortName': item['shortName'],
            'code': item['code'],
            'description': item['description'],
            'program': {'id': item['program']},
            'analyticsType': item['analyticsType'],
            'aggregationType': item['aggregationType'],
            'expression': item['expression'],
        }
        if item.get('filter'):
            payload['filter'] = item['filter']

        if args.apply:
            try:
                status, resp = api.post('/programIndicators', payload)
                plan.append({'action': 'created', 'name': item['name'], 'status': status, 'response': resp.get('response', {})})
            except urllib.error.HTTPError as e:
                body = e.read().decode('utf-8', errors='replace')
                plan.append({'action': 'error', 'name': item['name'], 'status': e.code, 'body': body})
        else:
            plan.append({'action': 'create', 'name': item['name'], 'payload': payload})

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    out_path = OUT_DIR / f'poc_safe_program_indicator_plan_{stamp}.json'
    out_path.write_text(json.dumps({'apply': args.apply, 'plan': plan}, indent=2) + '\n')
    print(json.dumps({'apply': args.apply, 'out': str(out_path), 'plan': plan}, indent=2))


if __name__ == '__main__':
    main()
