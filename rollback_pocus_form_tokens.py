#!/usr/bin/env python3
import json
import re
import urllib.request
import urllib.parse
import base64
from datetime import datetime, timezone
from pathlib import Path

OUT_DIR = Path('docs/seed-extracted/POCUS workbook_xlsx_xml')
STAGE_IDS = ['IbTUtwOtAv9','W59n2jjtC96','rEEiNX9vsPu','x1b6OtRwhHp','u8uTN2UL2cC','PKSwRZ8G4B6','ZqHWdbIE9f5','tT75nSXNpoz']
DATASET_IDS = ['cvbuXhPaoXv','kiRLtIkWxiT']


def api(cfg):
    base = cfg['base_url'].rstrip('/')
    token = base64.b64encode(f"{cfg['username']}:{cfg['password']}".encode()).decode()
    headers = {'Authorization': f'Basic {token}', 'Accept': 'application/json'}
    json_headers = {**headers, 'Content-Type': 'application/json'}
    return base, headers, json_headers


def get_json(base, headers, path):
    req = urllib.request.Request(base + path, headers=headers)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def put_json(base, headers, path, payload):
    req = urllib.request.Request(base + path, data=json.dumps(payload).encode(), headers=headers, method='PUT')
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.status, json.load(r)


def rollback_html(html):
    # Replace literal input markup with DHIS2 bracket tokens while preserving the surrounding table/layout HTML.
    def repl(match):
        raw_id = match.group(1)
        token = raw_id[:-4] if raw_id.endswith('-val') else raw_id
        return f'[{token}]'
    updated = re.sub(r'<input[^>]*\sid=["\']([A-Za-z0-9]{11}(?:-[A-Za-z0-9]{11})?-val)["\'][^>]*/?>', repl, html)
    return updated


def main():
    cfg = json.load(open('config.json'))
    base, headers, json_headers = api(cfg)
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    backup = {'generatedAt': stamp, 'stages': [], 'dataSets': []}
    results = {'generatedAt': stamp, 'stages': [], 'dataSets': []}

    for sid in STAGE_IDS:
        obj = get_json(base, headers, f'/programStages/{sid}.json?fields=id,name,dataEntryForm[id,name,htmlCode]')
        form = obj.get('dataEntryForm') or {}
        html = form.get('htmlCode', '')
        new_html = rollback_html(html)
        changed = html != new_html
        backup['stages'].append({'stageId': obj['id'], 'stageName': obj['name'], 'formId': form.get('id'), 'htmlCode': html})
        if changed and form.get('id'):
            status, resp = put_json(base, json_headers, f"/dataEntryForms/{form['id']}", {'id': form['id'], 'name': form.get('name') or '', 'htmlCode': new_html})
            results['stages'].append({'stageId': obj['id'], 'stageName': obj['name'], 'formId': form['id'], 'status': status, 'updated': True})
        else:
            results['stages'].append({'stageId': obj['id'], 'stageName': obj['name'], 'formId': form.get('id'), 'updated': False})

    for did in DATASET_IDS:
        obj = get_json(base, headers, f'/dataSets/{did}.json?fields=id,name,dataEntryForm[id,name,htmlCode]')
        form = obj.get('dataEntryForm') or {}
        html = form.get('htmlCode', '')
        new_html = rollback_html(html)
        changed = html != new_html
        backup['dataSets'].append({'dataSetId': obj['id'], 'dataSetName': obj['name'], 'formId': form.get('id'), 'htmlCode': html})
        if changed and form.get('id'):
            status, resp = put_json(base, json_headers, f"/dataEntryForms/{form['id']}", {'id': form['id'], 'name': form.get('name') or '', 'htmlCode': new_html})
            results['dataSets'].append({'dataSetId': obj['id'], 'dataSetName': obj['name'], 'formId': form['id'], 'status': status, 'updated': True})
        else:
            results['dataSets'].append({'dataSetId': obj['id'], 'dataSetName': obj['name'], 'formId': form.get('id'), 'updated': False})

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    backup_path = OUT_DIR / f'poc_form_token_rollback_backup_{stamp}.json'
    result_path = OUT_DIR / f'poc_form_token_rollback_result_{stamp}.json'
    backup_path.write_text(json.dumps(backup, indent=2) + '\n')
    result_path.write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps({'backup': str(backup_path), 'result': str(result_path), 'results': results}, indent=2))


if __name__ == '__main__':
    main()
