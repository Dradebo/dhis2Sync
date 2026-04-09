#!/usr/bin/env python3
import argparse
import base64
import json
import urllib.parse
import urllib.request
from pathlib import Path

PERCENTAGE_TYPE_ID = 'Qaanoac1X6x'

INDICATORS = [
    {
        'name': 'POC - USLB - Referral rate',
        'shortName': 'POC US referrals / scans',
        'code': 'POC_USLB_REFERRAL_RATE',
        'numerator': '#{AAEyjGeJDBp}',
        'denominator': '#{OtspK3Hb14g}',
        'description': 'Share of ultrasound scans that resulted in referral.',
    },
    {
        'name': 'POC - USLB - Hospital referral share',
        'shortName': 'POC US hosp referral share',
        'code': 'POC_USLB_HOSPITAL_REFERRAL_SHARE',
        'numerator': '#{iUbiSmdmCgX}',
        'denominator': '#{AAEyjGeJDBp}',
        'description': 'Share of ultrasound referrals sent to hospital.',
    },
    {
        'name': 'POC - USLB - Specialist referral share',
        'shortName': 'POC US specialist share',
        'code': 'POC_USLB_SPECIALIST_REFERRAL_SHARE',
        'numerator': '#{G8h6umGmXGL}',
        'denominator': '#{AAEyjGeJDBp}',
        'description': 'Share of ultrasound referrals sent to specialist physician.',
    },
    {
        'name': 'POC - USLB - Additional imaging referral share',
        'shortName': 'POC US imaging referral share',
        'code': 'POC_USLB_ADDITIONAL_IMAGING_REFERRAL_SHARE',
        'numerator': '#{mUHRP9lUz2u}',
        'denominator': '#{AAEyjGeJDBp}',
        'description': 'Share of ultrasound referrals sent for additional imaging.',
    },
    {
        'name': 'POC - USLB - Planned cesarean rate per scan',
        'shortName': 'POC US planned CS / scans',
        'code': 'POC_USLB_PLANNED_CS_RATE',
        'numerator': '#{KgIqvvzBYoc}',
        'denominator': '#{OtspK3Hb14g}',
        'description': 'Share of ultrasound scans leading to planned cesarean.',
    },
    {
        'name': 'POC - USLB - Emergent cesarean rate per scan',
        'shortName': 'POC US emergent CS / scans',
        'code': 'POC_USLB_EMERGENT_CS_RATE',
        'numerator': '#{BVvXkuqTi1q}',
        'denominator': '#{OtspK3Hb14g}',
        'description': 'Share of ultrasound scans leading to emergent cesarean.',
    },
    {
        'name': 'POC - USLB - Fetal distress share among emergent cesareans',
        'shortName': 'POC fetal distress / emerg CS',
        'code': 'POC_USLB_FETAL_DISTRESS_EMERGENT_CS_SHARE',
        'numerator': '#{ISQzc0fXLlQ}',
        'denominator': '#{BVvXkuqTi1q}',
        'description': 'Share of emergent cesareans attributed to fetal distress.',
    },
    {
        'name': 'POC - USLB - Detected complications requiring hospital referral rate',
        'shortName': 'POC US comp hosp ref / scans',
        'code': 'POC_USLB_COMPLICATION_HOSPITAL_REFERRAL_RATE',
        'numerator': '#{hXRzid66BUw}',
        'denominator': '#{OtspK3Hb14g}',
        'description': 'Share of scans with a detected complication requiring hospital referral.',
    },
    {
        'name': 'POC - USLB - Detected complications requiring specialist referral rate',
        'shortName': 'POC US comp spec ref / scans',
        'code': 'POC_USLB_COMPLICATION_SPECIALIST_REFERRAL_RATE',
        'numerator': '#{kI4LTYZQWhc}',
        'denominator': '#{OtspK3Hb14g}',
        'description': 'Share of scans with a detected complication requiring specialist referral.',
    },
    {
        'name': 'POC - USLB - Detected complications requiring additional imaging rate',
        'shortName': 'POC US comp imaging / scans',
        'code': 'POC_USLB_COMPLICATION_ADDITIONAL_IMAGING_RATE',
        'numerator': '#{bw7Bywc9LFT}',
        'denominator': '#{OtspK3Hb14g}',
        'description': 'Share of scans with a detected complication requiring additional imaging.',
    },
    {
        'name': 'POC - USLB - Detected complications leading to planned cesarean rate',
        'shortName': 'POC US comp planned CS / scans',
        'code': 'POC_USLB_COMPLICATION_PLANNED_CS_RATE',
        'numerator': '#{kh18gdWtwXT}',
        'denominator': '#{OtspK3Hb14g}',
        'description': 'Share of scans with a detected complication leading to planned cesarean.',
    },
    {
        'name': 'POC - USLB - Detected complications leading to emergent cesarean rate',
        'shortName': 'POC US comp emerg CS / scans',
        'code': 'POC_USLB_COMPLICATION_EMERGENT_CS_RATE',
        'numerator': '#{noe76vlG8kd}',
        'denominator': '#{OtspK3Hb14g}',
        'description': 'Share of scans with a detected complication leading to emergent cesarean.',
    },
    {
        'name': 'POC - USLB - Detected complications other rate',
        'shortName': 'POC US comp other / scans',
        'code': 'POC_USLB_COMPLICATION_OTHER_RATE',
        'numerator': '#{KVAHfYPLeLR}',
        'denominator': '#{OtspK3Hb14g}',
        'description': 'Share of scans with another detected complication outcome.',
    },
    {
        'name': 'POC - MWLB - Preterm vaginal share',
        'shortName': 'POC preterm vaginal share',
        'code': 'POC_MWLB_PRETERM_VAGINAL_SHARE',
        'numerator': '#{AMlXMmAfnW7}',
        'denominator': '#{teJ972S0TMK}',
        'description': 'Share of vaginal deliveries recorded as preterm.',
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
    existing = api.get('/indicators', {'fields': 'id,name,code', 'paging': 'false'}).get('indicators', [])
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
            'numerator': item['numerator'],
            'numeratorDescription': item['description'],
            'denominator': item['denominator'],
            'denominatorDescription': 'Indicator denominator based on the current live POC aggregate metadata.',
            'indicatorType': {'id': PERCENTAGE_TYPE_ID},
            'annualized': False,
            'decimals': 1,
        }
        if args.apply:
            status, resp = api.post('/indicators', payload)
            plan.append({'action': 'created', 'name': item['name'], 'status': status, 'response': resp.get('response', {})})
        else:
            plan.append({'action': 'create', 'name': item['name'], 'payload': payload})

    print(json.dumps({'apply': args.apply, 'plan': plan}, indent=2))


if __name__ == '__main__':
    main()
