#!/usr/bin/env python3
import argparse
import base64
import json
import os
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

OUT_DIR = Path('docs/seed-extracted/POCUS workbook_xlsx_xml')


class Dhis2:
    def __init__(self, base_url: str, username: str, password: str):
        self.base_url = base_url.rstrip('/')
        token = base64.b64encode(f'{username}:{password}'.encode()).decode()
        self.auth_header = {'Authorization': f'Basic {token}', 'Accept': 'application/json'}

    def get(self, path: str, params=None):
        url = self.base_url + path
        if params:
            url += '?' + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers=self.auth_header)
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.load(resp)


def load_config(path: str):
    cfg = json.load(open(path))
    return cfg['base_url'].rstrip('/'), cfg['username'], cfg['password']


def fetch_live_context(api: Dhis2):
    programs = api.get('/programs', {
        'fields': 'id,name,programType,programStages[id,name,programStageDataElements[compulsory,sortOrder,dataElement[id,name,formName,shortName,valueType,optionSet[id,name],aggregationType]]]',
        'paging': 'false',
    }).get('programs', [])
    data_sets = api.get('/dataSets', {
        'fields': 'id,name,dataSetElements[dataElement[id,name,formName,shortName,valueType,aggregationType,optionSet[id,name]]],sections[id,name]',
        'paging': 'false',
    }).get('dataSets', [])
    indicators = api.get('/indicators', {
        'fields': 'id,name,shortName,numerator,denominator,indicatorType[id,name],annualized',
        'paging': 'false',
    }).get('indicators', [])
    program_indicators = api.get('/programIndicators', {
        'fields': 'id,name,shortName,program[id,name],expression,filter,aggregationType,analyticsType',
        'paging': 'false',
    }).get('programIndicators', [])
    option_sets = api.get('/optionSets', {
        'fields': 'id,name,options[id,name,code,sortOrder]',
        'paging': 'false',
    }).get('optionSets', [])
    return programs, data_sets, indicators, program_indicators, option_sets


def de_map_from_programs(programs):
    by_program = defaultdict(list)
    by_uid = {}
    for program in programs:
        if 'POC' not in program['name'] and 'POCUS' not in program['name']:
            continue
        for stage in program.get('programStages', []):
            for psde in stage.get('programStageDataElements', []):
                de = psde['dataElement']
                row = {
                    'programId': program['id'],
                    'programName': program['name'],
                    'programType': program['programType'],
                    'stageId': stage['id'],
                    'stageName': stage['name'],
                    'sortOrder': psde.get('sortOrder'),
                    'compulsory': bool(psde.get('compulsory')),
                    'id': de['id'],
                    'name': de['name'],
                    'formName': de.get('formName'),
                    'shortName': de.get('shortName'),
                    'valueType': de.get('valueType'),
                    'aggregationType': de.get('aggregationType'),
                    'optionSet': (de.get('optionSet') or {}).get('name'),
                }
                by_program[program['id']].append(row)
                by_uid[de['id']] = row
    return by_program, by_uid


def de_map_from_datasets(data_sets):
    by_dataset = defaultdict(list)
    by_uid = {}
    for ds in data_sets:
        if 'POC' not in ds['name'] and 'POCUS' not in ds['name']:
            continue
        for dse in ds.get('dataSetElements', []):
            de = dse['dataElement']
            row = {
                'dataSetId': ds['id'],
                'dataSetName': ds['name'],
                'id': de['id'],
                'name': de['name'],
                'formName': de.get('formName'),
                'shortName': de.get('shortName'),
                'valueType': de.get('valueType'),
                'aggregationType': de.get('aggregationType'),
                'optionSet': (de.get('optionSet') or {}).get('name'),
            }
            by_dataset[ds['id']].append(row)
            by_uid[de['id']] = row
    return by_dataset, by_uid


def option_set_code_map(option_sets):
    out = {}
    for os in option_sets:
        out[os['name']] = [
            {'name': o['name'], 'code': o.get('code'), 'sortOrder': o.get('sortOrder')} for o in sorted(os.get('options', []), key=lambda x: x.get('sortOrder') or 0)
        ]
    return out


def find_de(rows, needle):
    for row in rows:
        if row['name'] == needle:
            return row
    for row in rows:
        if needle in row['name']:
            return row
    raise KeyError(needle)


def find_de_any(rows, needles):
    """
    Try multiple candidate labels for a DE. This keeps the audit resilient to small wording changes.
    """
    last = None
    for needle in needles:
        try:
            return find_de(rows, needle)
        except KeyError as exc:
            last = exc
    raise last or KeyError(str(needles))


def tracker_candidates(program_rows, option_codes):
    rows = program_rows['l2ID8Y8XC3M']
    selector = find_de(rows, 'Is this the pre-test or post test?')
    osce_rows = [r for r in rows if 'POC - OSCE - ' in r['name']]
    pre_rows = [r for r in rows if 'POC - Pre-test ' in r['name'] or 'POC - Pre-test Q' in r['name'] or 'POC - Pre-test Question' in r['name']]
    post_rows = [r for r in rows if 'POC - Post-test ' in r['name'] or 'POC - Post-test Q' in r['name']]
    return {
        'ready': [
            {
                'kind': 'programIndicator',
                'scope': 'Tracker',
                'name': 'POC - Tracker - Pre-test submissions',
                'purpose': 'Count tracker test events marked as pre-test.',
                'dependsOn': [selector['id']],
                'logic': f"Count events where {selector['id']} == 'Pre-test'",
            },
            {
                'kind': 'programIndicator',
                'scope': 'Tracker',
                'name': 'POC - Tracker - Post-test submissions',
                'purpose': 'Count tracker test events marked as post test.',
                'dependsOn': [selector['id']],
                'logic': f"Count events where {selector['id']} == 'Post test'",
            },
            {
                'kind': 'programIndicator',
                'scope': 'Tracker OSCE',
                'name': 'POC - Tracker - OSCE mean criterion score',
                'purpose': 'Average proficiency score across OSCE rubric items.',
                'dependsOn': [r['id'] for r in osce_rows],
                'logic': 'Per-event mean of the 13 OSCE integer fields coded 0/1/2, then average across events.',
            },
            {
                'kind': 'programIndicator',
                'scope': 'Tracker OSCE',
                'name': 'POC - Tracker - OSCE mastery rate by criterion',
                'purpose': 'Share of OSCE assessments scored at code 2 for each rubric item.',
                'dependsOn': [r['id'] for r in osce_rows],
                'logic': "For each criterion, count events where value == '2' divided by all completed OSCE events.",
            },
        ],
        'blocked': [
            {
                'scope': 'Tracker test scores',
                'blocker': 'The merged test stage stores question responses only. There is no answer-key DE, score DE, or derived total score DE live.',
                'blockedIndicators': [
                    'Pre-test mean score',
                    'Post-test mean score',
                    'Mean score improvement',
                    'Share of trainees with score improvement above threshold',
                ],
                'dependsOn': [selector['id']] + [r['id'] for r in pre_rows] + [r['id'] for r in post_rows],
                'recommendedFix': 'Add stored total score DEs for pre-test and post-test, or add a scoring service/program rule workflow outside the form UI.',
            }
        ],
        'optionSet': option_codes.get(selector['optionSet']),
    }


def course_candidates(program_rows):
    rows = program_rows['vIlDkm2XZ47']
    qids = [r['id'] for r in rows]
    return [
        {
            'kind': 'programIndicator',
            'scope': 'Course assessment',
            'name': 'POC - Course Assessment - Response volume',
            'purpose': 'Count submitted course assessment events.',
            'dependsOn': [],
            'logic': 'Event count.',
        },
        {
            'kind': 'programIndicator',
            'scope': 'Course assessment',
            'name': 'POC - Course Assessment - Mean score by question',
            'purpose': 'Average each 1-5 Likert question because values are stored as integers.',
            'dependsOn': qids,
            'logic': 'Average each question field separately; roll up by cohort/facility/period.',
        },
        {
            'kind': 'programIndicator',
            'scope': 'Course assessment',
            'name': 'POC - Course Assessment - Favorable response rate',
            'purpose': 'Share of responses that are Agree/Strongly agree on each question.',
            'dependsOn': qids,
            'logic': 'For each question, numerator is values 4 or 5; denominator is non-null responses.',
        },
    ]


def ipdcf_candidates(program_rows):
    rows = program_rows['sRT2req8SUi']
    us_count = find_de(rows, '9a. Number of ultrasound scans')
    mode_flags = [
        find_de(rows, '7. Mode of delivery - spontaneous vaginal'),
        find_de(rows, '7. Mode of delivery - induced vaginal'),
        find_de(rows, '7. Mode of delivery - planned cesarean'),
        find_de(rows, '7. Mode of delivery - emergent cesarean'),
    ]
    delivery_complications = [r for r in rows if '8' in r['name'] and 'Delivery complications' in r['name']]
    pregnancy_conditions = [r for r in rows if '5' in r['name'] and any(x in r['name'] for x in ['Gestational diabetes', 'Gestational hypertension', 'Preeclampsia', 'Blood clot', 'Placenta previa', 'Placental abruption'])]
    return [
        {
            'kind': 'programIndicator',
            'scope': 'IPDCF',
            'name': 'POC - IPDCF - Records with ultrasound use',
            'purpose': 'Share of reviewed records with at least one ultrasound scan captured.',
            'dependsOn': [us_count['id']],
            'logic': f"Count events where {us_count['id']} > 0 divided by all events.",
        },
        {
            'kind': 'programIndicator',
            'scope': 'IPDCF',
            'name': 'POC - IPDCF - Mean ultrasound scans per reviewed record',
            'purpose': 'Average number of scans in reviewed patient records.',
            'dependsOn': [us_count['id']],
            'logic': f"Average value of {us_count['id']}.",
        },
        {
            'kind': 'programIndicator',
            'scope': 'IPDCF',
            'name': 'POC - IPDCF - Delivery mode distribution',
            'purpose': 'Distribution of spontaneous vaginal, induced vaginal, planned cesarean, emergent cesarean.',
            'dependsOn': [r['id'] for r in mode_flags],
            'logic': 'One indicator per flag: count true values divided by all reviewed records.',
        },
        {
            'kind': 'programIndicator',
            'scope': 'IPDCF',
            'name': 'POC - IPDCF - Delivery complication rate',
            'purpose': 'Share of reviewed records with PPH, emergent cesarean need, or NICU transfer.',
            'dependsOn': [r['id'] for r in delivery_complications],
            'logic': 'One indicator per complication flag; optionally a composite any-complication indicator.',
        },
        {
            'kind': 'programIndicator',
            'scope': 'IPDCF',
            'name': 'POC - IPDCF - Pregnancy condition prevalence',
            'purpose': 'Share of reviewed records with specific index-pregnancy conditions.',
            'dependsOn': [r['id'] for r in pregnancy_conditions],
            'logic': 'One indicator per condition flag; denominator is all reviewed records.',
        },
    ]


def qualitative_candidates(program_rows):
    return {
        'ready': [
            {
                'kind': 'programIndicator',
                'scope': 'Qualitative surveys',
                'name': 'POC - Qualitative survey - Response volume',
                'purpose': 'Event count for qualitative midwife and patient surveys.',
                'dependsOn': [],
                'logic': 'Count events by program and period.',
            }
        ],
        'blocked': [
            {
                'scope': 'Qualitative surveys',
                'blocker': 'The live qualitative tools contain long-text narrative fields only. There is no coded sentiment or theme field live.',
                'blockedIndicators': [
                    'Sentiment distribution',
                    'Theme frequency',
                    'Negative sentiment rate',
                ],
                'recommendedFix': 'Add coded sentiment/theme DEs or classify text externally and write results back to DHIS2.',
            }
        ],
    }


def quant_midwife_candidates(program_rows, option_codes):
    rows = program_rows['qd0vN0vV8G1']
    confidence_rows = [r for r in rows if 'POC - Midwife: Confidence:' in r['name']]
    return {
        'ready': [
            {
                'kind': 'programIndicator',
                'scope': 'Quantitative midwife',
                'name': 'POC - Midwife - Response volume',
                'purpose': 'Count completed midwife quantitative surveys.',
                'dependsOn': [],
                'logic': 'Event count.',
            },
            {
                'kind': 'programIndicator',
                'scope': 'Quantitative midwife',
                'name': 'POC - Midwife - High confidence share by skill',
                'purpose': 'Share of respondents selecting somewhat/extremely confident for each confidence item.',
                'dependsOn': [r['id'] for r in confidence_rows],
                'logic': 'For each item, count confidence option codes mapped to the top two response levels.',
            },
            {
                'kind': 'programIndicator',
                'scope': 'Quantitative midwife',
                'name': 'POC - Midwife - Recommend POCUS strongly',
                'purpose': 'Share of respondents selecting the strongest recommendation option.',
                'dependsOn': [
                    find_de_any(
                        rows,
                        [
                            'Recommend POC to colleague',
                            'Recommend POCUS to colleague',
                            'Recommend POCUS to a colleague',
                            'Recommend POC to a colleague',
                            'Recommend POC to colleagues',
                            'Recommend POCUS to colleagues',
                        ],
                    )['id']
                ],
                'logic': 'Count events where recommend option == Very likely divided by all responses.',
            },
            {
                'kind': 'programIndicator',
                'scope': 'Quantitative midwife',
                'name': 'POC - Midwife - Equipment barrier prevalence',
                'purpose': 'Share of respondents reporting each operational barrier.',
                'dependsOn': [r['id'] for r in rows if 'POC - Midwife: Barrier:' in r['name']],
                'logic': 'One indicator per true-only barrier flag; denominator is all survey events.',
            },
        ],
        'blocked': [
            {
                'scope': 'Quantitative midwife',
                'blocker': 'Most Likert-style responses are stored as text codes, not numeric values. Straight averages need explicit ordinal mapping, not raw aggregation.',
                'blockedIndicators': [
                    'Mean confidence score across all items',
                    'Mean management-change frequency',
                    'Mean current-use frequency',
                    'Mean overall opinion score',
                ],
                'recommendedFix': 'Either convert option codes to numeric ordinals in stored values, or create indicator-specific code-group proportions instead of means.',
            }
        ],
        'optionSets': {
            'POCUS - Midwife confidence 5-point': option_codes.get('POCUS - Midwife confidence 5-point'),
            'POCUS - Management change frequency': option_codes.get('POCUS - Management change frequency'),
            'POCUS - Current use frequency': option_codes.get('POCUS - Current use frequency'),
            'POCUS - Recommend POCUS (3-point)': option_codes.get('POCUS - Recommend POCUS (3-point)'),
            'POCUS - Overall opinion (5-point)': option_codes.get('POCUS - Overall opinion (5-point)'),
        },
    }


def quant_patient_candidates(program_rows, option_codes):
    rows = program_rows['fkKwvjpL9lL']
    return {
        'ready': [
            {
                'kind': 'programIndicator',
                'scope': 'Quantitative patient',
                'name': 'POC - Patient - Consent completion rate',
                'purpose': 'Share of survey records with consent marked true.',
                'dependsOn': [find_de(rows, 'Consent given')['id']],
                'logic': 'Count true values divided by all events.',
            },
            {
                'kind': 'programIndicator',
                'scope': 'Quantitative patient',
                'name': 'POC - Patient - Scan explained rate',
                'purpose': 'Share of patients who had the procedure explained and screen explained.',
                'dependsOn': [find_de(rows, 'Procedure explained before scan')['id'], find_de(rows, 'Screen explained by midwife')['id']],
                'logic': 'One indicator per boolean field; denominator is all patient survey events.',
            },
            {
                'kind': 'programIndicator',
                'scope': 'Quantitative patient',
                'name': 'POC - Patient - Return and recommendation intent',
                'purpose': 'Share willing to return for future ultrasound and likely to recommend.',
                'dependsOn': [find_de(rows, 'Would return for future ultrasound')['id'], find_de(rows, 'Recommend ultrasound to family/friends')['id']],
                'logic': 'Count true return intent and top-box recommendation responses.',
            },
            {
                'kind': 'programIndicator',
                'scope': 'Quantitative patient',
                'name': 'POC - Patient - Ultrasound results communicated',
                'purpose': 'Distribution of normal / abnormal / do not know communication results.',
                'dependsOn': [find_de(rows, 'Ultrasound results told')['id']],
                'logic': 'Three count/share indicators by coded result option.',
            },
        ],
        'blocked': [
            {
                'scope': 'Quantitative patient',
                'blocker': 'Satisfaction, anxiety, confidence, and recommendation dimensions use text-coded option sets rather than numeric storage.',
                'blockedIndicators': [
                    'Mean satisfaction with ultrasound today',
                    'Mean satisfaction with care today',
                    'Mean anxiety before scan',
                    'Mean anxiety during scan',
                    'Mean confidence pregnancy healthy',
                ],
                'recommendedFix': 'Use top-box / low-box shares now, or migrate ordinal option codes to numeric values for mean-score analytics.',
            }
        ],
        'optionSets': {
            'POCUS - Satisfaction 5-point': option_codes.get('POCUS - Satisfaction 5-point'),
            'POCUS - Anxiety scale': option_codes.get('POCUS - Anxiety scale'),
            'POCUS - Ultrasound results': option_codes.get('POCUS - Ultrasound results'),
            'POCUS - Confidence pregnancy healthy': option_codes.get('POCUS - Confidence pregnancy healthy'),
            'POCUS - Confidence 4-point': option_codes.get('POCUS - Confidence 4-point'),
            'POCUS - Recommend likelihood 5-point': option_codes.get('POCUS - Recommend likelihood 5-point'),
        },
    }


def dataset_candidates(dataset_rows):
    mat = dataset_rows['cvbuXhPaoXv']
    us = dataset_rows['kiRLtIkWxiT']
    total_scans = find_de(us, 'POC - USLB - 1. Total ultrasound scans')
    referrals = find_de(us, 'POC - USLB - 2. Ultrasound referrals')
    specialist = find_de(us, 'POC - USLB - 2a. i) Ultrasound referrals - specialist physician')
    hospital = find_de(us, 'POC - USLB - 2a. ii) Ultrasound referrals - hospital')
    imaging = find_de(us, 'POC - USLB - 2a. iii) Ultrasound referrals - additional imaging')
    planned_cs = find_de(us, 'POC - USLB - 3. Planned cesareans')
    emergent_cs = find_de(us, 'POC - USLB - 4. Emergent cesareans')
    fetal_distress = find_de(us, 'POC - USLB - 4a. Emergent cesareans (fetal distress)')
    comp_rows = [r for r in us if 'Detected complications - ' in r['name']]
    vag = find_de(mat, 'POC - MWLB - 1. Vaginal deliveries')
    preterm_vag = find_de(mat, 'POC - MWLB - 1. Vaginal deliveries - preterm')
    return {
        'ready': [
            {
                'kind': 'indicator',
                'scope': 'Ultrasound logbook',
                'name': 'POC - USLB - Referral rate',
                'purpose': 'Share of scans that resulted in referral.',
                'dependsOn': [referrals['id'], total_scans['id']],
                'numerator': f"#{{{referrals['id']}}}",
                'denominator': f"#{{{total_scans['id']}}}",
            },
            {
                'kind': 'indicator',
                'scope': 'Ultrasound logbook',
                'name': 'POC - USLB - Hospital referral share',
                'purpose': 'Share of referrals that went to hospital.',
                'dependsOn': [hospital['id'], referrals['id']],
                'numerator': f"#{{{hospital['id']}}}",
                'denominator': f"#{{{referrals['id']}}}",
            },
            {
                'kind': 'indicator',
                'scope': 'Ultrasound logbook',
                'name': 'POC - USLB - Specialist referral share',
                'purpose': 'Share of referrals sent to specialist physician.',
                'dependsOn': [specialist['id'], referrals['id']],
                'numerator': f"#{{{specialist['id']}}}",
                'denominator': f"#{{{referrals['id']}}}",
            },
            {
                'kind': 'indicator',
                'scope': 'Ultrasound logbook',
                'name': 'POC - USLB - Additional imaging referral share',
                'purpose': 'Share of referrals sent for additional imaging.',
                'dependsOn': [imaging['id'], referrals['id']],
                'numerator': f"#{{{imaging['id']}}}",
                'denominator': f"#{{{referrals['id']}}}",
            },
            {
                'kind': 'indicator',
                'scope': 'Ultrasound logbook',
                'name': 'POC - USLB - Planned cesarean rate per scan',
                'purpose': 'Share of scans leading to planned cesarean.',
                'dependsOn': [planned_cs['id'], total_scans['id']],
                'numerator': f"#{{{planned_cs['id']}}}",
                'denominator': f"#{{{total_scans['id']}}}",
            },
            {
                'kind': 'indicator',
                'scope': 'Ultrasound logbook',
                'name': 'POC - USLB - Emergent cesarean rate per scan',
                'purpose': 'Share of scans leading to emergent cesarean.',
                'dependsOn': [emergent_cs['id'], total_scans['id']],
                'numerator': f"#{{{emergent_cs['id']}}}",
                'denominator': f"#{{{total_scans['id']}}}",
            },
            {
                'kind': 'indicator',
                'scope': 'Ultrasound logbook',
                'name': 'POC - USLB - Fetal distress share among emergent cesareans',
                'purpose': 'Share of emergent cesareans attributed to fetal distress.',
                'dependsOn': [fetal_distress['id'], emergent_cs['id']],
                'numerator': f"#{{{fetal_distress['id']}}}",
                'denominator': f"#{{{emergent_cs['id']}}}",
            },
            {
                'kind': 'indicator',
                'scope': 'Ultrasound logbook',
                'name': 'POC - USLB - Detected complication rates',
                'purpose': 'Rates for each detected complication outcome over total scans.',
                'dependsOn': [r['id'] for r in comp_rows] + [total_scans['id']],
                'numerator': 'One indicator per detected complication DE',
                'denominator': f"#{{{total_scans['id']}}}",
            },
            {
                'kind': 'indicator',
                'scope': 'Maternity logbook',
                'name': 'POC - MWLB - Preterm vaginal share',
                'purpose': 'Share of vaginal deliveries recorded as preterm.',
                'dependsOn': [preterm_vag['id'], vag['id']],
                'numerator': f"#{{{preterm_vag['id']}}}",
                'denominator': f"#{{{vag['id']}}}",
            },
        ],
        'blocked': [
            {
                'scope': 'Maternity logbook',
                'blocker': 'The live dataset does not contain total planned cesareans, total emergent cesareans, or total births across all delivery modes. It stores counts by reason only.',
                'blockedIndicators': [
                    'Cesarean section rate',
                    'PPH rate over all births',
                    'NICU admission rate over all births',
                ],
                'recommendedFix': 'Add explicit total planned cesarean, total emergent cesarean, and total births DEs if those rates are required.',
            }
        ],
    }


def build_report(programs, data_sets, indicators, program_indicators, option_sets):
    program_rows, _ = de_map_from_programs(programs)
    dataset_rows, _ = de_map_from_datasets(data_sets)
    option_codes = option_set_code_map(option_sets)

    matching_indicators = [i for i in indicators if any(tok in (i.get('name') or '') or tok in (i.get('shortName') or '') for tok in ['POC', 'POCUS'])]
    matching_program_indicators = [i for i in program_indicators if any(tok in (i.get('name') or '') for tok in ['POC', 'POCUS']) or any(tok in ((i.get('program') or {}).get('name') or '') for tok in ['POC', 'POCUS'])]

    # Candidate generation is best-effort. Live wording and DE naming can change; keep the audit running and
    # record failures as blocked items instead of crashing.
    blocked_generation = []

    def _fail(scope: str, exc: Exception):
        blocked_generation.append(
            {
                'scope': scope,
                'blocker': f'Candidate generation failed: {type(exc).__name__}: {exc}',
                'blockedIndicators': [],
                'recommendedFix': 'Re-run with updated DE label mappings or inspect the live program stage DE names.',
            }
        )

    try:
        course = course_candidates(program_rows)
    except Exception as exc:
        _fail('Course assessment', exc)
        course = []

    try:
        tracker = tracker_candidates(program_rows, option_codes)
    except Exception as exc:
        _fail('Tracker', exc)
        tracker = {'ready': [], 'blocked': [], 'optionSet': None}

    try:
        ipdcf = ipdcf_candidates(program_rows)
    except Exception as exc:
        _fail('IPDCF', exc)
        ipdcf = []

    try:
        qualitative = qualitative_candidates(program_rows)
    except Exception as exc:
        _fail('Qualitative surveys', exc)
        qualitative = {'ready': [], 'blocked': []}

    try:
        quant_midwife = quant_midwife_candidates(program_rows, option_codes)
    except Exception as exc:
        _fail('Quantitative midwife', exc)
        quant_midwife = {'ready': [], 'blocked': [], 'optionSets': {}}

    try:
        quant_patient = quant_patient_candidates(program_rows, option_codes)
    except Exception as exc:
        _fail('Quantitative patient', exc)
        quant_patient = {'ready': [], 'blocked': [], 'optionSets': {}}

    try:
        datasets = dataset_candidates(dataset_rows)
    except Exception as exc:
        _fail('Aggregate data sets', exc)
        datasets = {'ready': [], 'blocked': []}

    ready = course + tracker['ready'] + ipdcf + qualitative['ready'] + quant_midwife['ready'] + quant_patient['ready'] + datasets['ready']
    blocked = (
        tracker.get('blocked', [])
        + qualitative.get('blocked', [])
        + quant_midwife.get('blocked', [])
        + quant_patient.get('blocked', [])
        + datasets.get('blocked', [])
        + blocked_generation
    )

    return {
        'generatedAt': datetime.now(timezone.utc).isoformat(),
        'sourceOfTruth': 'live instance',
        'liveInventory': {
            'programs': [
                {
                    'id': p['id'],
                    'name': p['name'],
                    'programType': p['programType'],
                    'stages': [
                        {'id': s['id'], 'name': s['name'], 'dataElementCount': len(s.get('programStageDataElements', []))}
                        for s in p.get('programStages', [])
                    ],
                }
                for p in programs if 'POC' in p['name'] or 'POCUS' in p['name']
            ],
            'dataSets': [
                {
                    'id': ds['id'],
                    'name': ds['name'],
                    'dataElementCount': len(ds.get('dataSetElements', [])),
                    'sectionCount': len(ds.get('sections', [])),
                }
                for ds in data_sets if 'POC' in ds['name'] or 'POCUS' in ds['name']
            ],
            'indicators': matching_indicators,
            'programIndicators': matching_program_indicators,
        },
        'readyCandidates': ready,
        'blockedCandidates': blocked,
        'referenceOptionSets': {
            'trackerTestSelector': tracker['optionSet'],
            'quantMidwife': quant_midwife.get('optionSets') or {},
            'quantPatient': quant_patient.get('optionSets') or {},
        },
    }


def to_markdown(report):
    lines = []
    lines.append('# POC Live Indicator Audit')
    lines.append('')
    lines.append(f"Date: {report['generatedAt']}")
    lines.append('Source of truth: live QA instance')
    lines.append('')
    live = report['liveInventory']
    lines.append('## Live Inventory')
    lines.append('')
    lines.append(f"- Programs in scope: {len(live['programs'])}")
    lines.append(f"- Data sets in scope: {len(live['dataSets'])}")
    lines.append(f"- Existing classic indicators in scope: {len(live['indicators'])}")
    lines.append(f"- Existing program indicators in scope: {len(live['programIndicators'])}")
    lines.append('')
    for p in live['programs']:
        stage_bits = ', '.join(f"{s['name']} ({s['dataElementCount']} DEs)" for s in p['stages'])
        lines.append(f"- `{p['name']}`: {stage_bits}")
    for ds in live['dataSets']:
        lines.append(f"- `{ds['name']}`: {ds['dataElementCount']} DEs across {ds['sectionCount']} sections")
    lines.append('')
    if live['indicators']:
        lines.append('## Existing Classic Indicator')
        lines.append('')
        for ind in live['indicators']:
            lines.append(f"- `{ind['id']}` `{ind['name']}`")
            lines.append(f"  - shortName: `{ind.get('shortName')}`")
            lines.append(f"  - numerator: `{ind.get('numerator')}`")
            lines.append(f"  - denominator: `{ind.get('denominator')}`")
        lines.append('')
    lines.append('## Ready Now')
    lines.append('')
    for item in report['readyCandidates']:
        lines.append(f"- `{item['name']}` [{item['kind']}]")
        lines.append(f"  - scope: {item['scope']}")
        lines.append(f"  - purpose: {item['purpose']}")
        if 'logic' in item:
            lines.append(f"  - logic: {item['logic']}")
        if 'numerator' in item:
            lines.append(f"  - numerator: `{item['numerator']}`")
        if 'denominator' in item:
            lines.append(f"  - denominator: `{item['denominator']}`")
        lines.append(f"  - dependsOn: {', '.join(item.get('dependsOn', [])) or 'none'}")
    lines.append('')
    lines.append('## Blocked or Needs Design Decision')
    lines.append('')
    for item in report['blockedCandidates']:
        lines.append(f"- `{item['scope']}`")
        lines.append(f"  - blocker: {item['blocker']}")
        lines.append(f"  - blocked indicators: {', '.join(item['blockedIndicators'])}")
        lines.append(f"  - recommended fix: {item['recommendedFix']}")
        if item.get('dependsOn'):
            lines.append(f"  - dependsOn: {', '.join(item['dependsOn'])}")
    lines.append('')
    lines.append('## Immediate Build Order')
    lines.append('')
    lines.append('- Build classic indicators for the ultrasound logbook first. Those use stable aggregate DEs and have the least implementation risk.')
    lines.append('- Build tracker program indicators next for submission counts and OSCE rubric performance.')
    lines.append('- Build boolean-share program indicators for IPDCF and the quantitative surveys before attempting any mean-score analytics on text-coded option sets.')
    lines.append('- Defer test scoring, qualitative sentiment/theme indicators, and maternity total-delivery rates until the required source fields exist live.')
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default='config.json')
    args = parser.parse_args()

    base_url, username, password = load_config(args.config)
    api = Dhis2(base_url, username, password)
    programs, data_sets, indicators, program_indicators, option_sets = fetch_live_context(api)
    report = build_report(programs, data_sets, indicators, program_indicators, option_sets)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    json_path = OUT_DIR / f'poc_live_indicator_audit_{stamp}.json'
    md_path = OUT_DIR / f'poc_live_indicator_audit_{stamp}.md'
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    md_path.write_text(to_markdown(report))

    print(json.dumps({
        'json': str(json_path),
        'md': str(md_path),
        'readyCandidates': len(report['readyCandidates']),
        'blockedAreas': len(report['blockedCandidates']),
        'existingIndicators': len(report['liveInventory']['indicators']),
        'existingProgramIndicators': len(report['liveInventory']['programIndicators']),
    }, indent=2))


if __name__ == '__main__':
    main()
