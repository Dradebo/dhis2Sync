#!/usr/bin/env python3
import json
import re
import urllib.request
import base64
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path('docs/seed-extracted/POCUS workbook_xlsx_xml')
PREVIEW_DIR = ROOT / 'form_previews'
PAYLOAD_PATH = ROOT / 'custom_forms_metadata_payload.json'
OUT_DIR = ROOT

RESTORE_MAP = {
    'uqS5woWHHXe': PREVIEW_DIR / 'programStage_IbTUtwOtAv9_POCUS___Course_Assessment.html',
    'uRIxNh34kd5': PAYLOAD_PATH,
    'v2bOOZ2WfiL': PAYLOAD_PATH,
    'iAx3uBlZHss': PAYLOAD_PATH,
    'SqSumwABrtB': PAYLOAD_PATH,
    'yQkP5ABjk4U': PREVIEW_DIR / 'programStage_ZqHWdbIE9f5_OSCE_Evaluation.html',
    'i0YZ6nO0lVd': PREVIEW_DIR / 'programStage_tT75nSXNpoz_POCUS___Individual_Patient_Data_Collection_Form.html',
    'imVxeoNYbsK': PREVIEW_DIR / 'dataSet_cvbuXhPaoXv_POCUS___Maternity_Ward_Logbook.html',
    'X8MJWt6fcjM': PREVIEW_DIR / 'dataSet_kiRLtIkWxiT_POCUS___Ultrasound_Logbook.html',
}

TARGETS = [
    ('programStages', 'IbTUtwOtAv9'),
    ('programStages', 'W59n2jjtC96'),
    ('programStages', 'rEEiNX9vsPu'),
    ('programStages', 'x1b6OtRwhHp'),
    ('programStages', 'u8uTN2UL2cC'),
    ('programStages', 'ZqHWdbIE9f5'),
    ('programStages', 'tT75nSXNpoz'),
    ('dataSets', 'cvbuXhPaoXv'),
    ('dataSets', 'kiRLtIkWxiT'),
]


def load_cfg():
    cfg = json.load(open('config.json'))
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


def extract_preview_html(path: Path) -> str:
    text = path.read_text()
    m = re.search(r"(<div class='pocus-custom-form'.*?</div>)\s*</body>", text, re.S)
    if not m:
        raise RuntimeError(f'Could not extract form HTML from {path}')
    return m.group(1)


def extract_payload_html(form_id: str) -> str:
    obj = json.load(open(PAYLOAD_PATH))
    for item in obj['dataEntryForms']:
        if item['id'] == form_id:
            return item['htmlCode']
    raise KeyError(form_id)


def source_html(form_id: str) -> str:
    source = RESTORE_MAP[form_id]
    if source == PAYLOAD_PATH:
        return extract_payload_html(form_id)
    return extract_preview_html(source)


def main():
    base, headers, json_headers = load_cfg()
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    backup = {'generatedAt': stamp, 'targets': []}
    result = {'generatedAt': stamp, 'targets': []}

    for kind, uid in TARGETS:
        obj = get_json(base, headers, f'/{kind[:-1]}/{uid}.json?fields=id,name,dataEntryForm[id,name,htmlCode]')
        form = obj.get('dataEntryForm') or {}
        form_id = form.get('id')
        if not form_id or form_id not in RESTORE_MAP:
            result['targets'].append({'kind': kind, 'uid': uid, 'name': obj['name'], 'formId': form_id, 'updated': False, 'reason': 'no restore source'})
            continue
        previous = form.get('htmlCode', '')
        restored = source_html(form_id)
        backup['targets'].append({'kind': kind, 'uid': uid, 'name': obj['name'], 'formId': form_id, 'htmlCode': previous})
        status, _ = put_json(base, json_headers, f"/dataEntryForms/{form_id}", {'id': form_id, 'name': form.get('name') or '', 'htmlCode': restored})
        result['targets'].append({'kind': kind, 'uid': uid, 'name': obj['name'], 'formId': form_id, 'status': status, 'updated': True})

    backup_path = OUT_DIR / f'poc_prechange_form_restore_backup_{stamp}.json'
    result_path = OUT_DIR / f'poc_prechange_form_restore_result_{stamp}.json'
    backup_path.write_text(json.dumps(backup, indent=2) + '\n')
    result_path.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'backup': str(backup_path), 'result': str(result_path), 'resultData': result}, indent=2))


if __name__ == '__main__':
    main()
