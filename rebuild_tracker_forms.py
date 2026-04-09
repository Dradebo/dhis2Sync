import base64, html, json, urllib.parse, urllib.request
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path('/Users/sean/Documents/GitHub/dhis2Sync')
ENV = ROOT / '.env.qa'
OUT = ROOT / 'docs/seed-extracted/POCUS workbook_xlsx_xml'

TEST_STAGE_ID = 'PKSwRZ8G4B6'
TEST_FORM_ID = 'FzoZ9yWlDNk'
OSCE_STAGE_ID = 'ZqHWdbIE9f5'
OSCE_FORM_ID = 'yQkP5ABjk4U'

TEST_QUESTION_BANK = [
    {
        'prompt': 'You are performing an amniotic fluid assessment by measuring the single deepest pocket and find it to be within normal range at 4.5cm. What best describes the sonographic appearance of amniotic fluid?',
        'options': ['Anechoic', 'Hyperechoic', 'Heterogeneous', 'Isoechoic', 'Reverberation'],
    },
    {
        'prompt': 'Your 20-year-old patient presents to you at 37 weeks’ gestational age because she is not feeling her baby move anymore. You perform a physical exam and do an ultrasound, and you assess fetal heart rate (see image below). What best describes the baby’s fetal heart rate?',
        'options': ['Fetal Bradycardia', 'Fetal Tachycardia', 'Normal Fetal Heart Rate'],
    },
    {
        'prompt': 'A 23 year old G2P1 at 32 weeks’ gestational age is presenting with vaginal bleeding. You perform an ultrasound above the pubic symphysis and see the following image. What letter in the image below is suggestive of placenta previa?',
        'options': ['A', 'B', 'C', 'E'],
    },
    {
        'prompt': 'A 30 year old G3P1 at 35 weeks’ gestation by last menstrual period is being evaluated for the first time by you. You perform the first ultrasound of her pregnancy. You decide to do an overview exam and see the following. This finding highlighted in yellow suggests which of the following?',
        'options': ['Singleton Pregnancy', 'Membrane suggesting more than 1 fetal sac', 'Oligohydramnios', 'Polyhydramnios'],
    },
    {
        'prompt': 'True or False. The single deepest pocket measurement (SDP) is less accurate than amniotic fluid index (AFI) for amniotic fluid assessment. The SDP leads to more unnecessary labor induction than AFI.',
        'options': ['True', 'False'],
    },
    {
        'prompt': 'Your patient at 34 weeks gestational age has a fundal height of 28cm. You perform an ultrasound and find the single deepest pocket to be less than 1.2cm. What is your diagnosis?',
        'options': ['Oligohydramnios', 'Polyhydramnios', 'Placenta Previa', 'Low Lying Placenta', 'Breech Presentation'],
    },
    {
        'prompt': 'What best describes fetal presentation?',
        'options': [
            'The axis the fetal spine relative to the maternal spine',
            'The axis the fetal spine relative to the maternal pelvis',
            'The part of the fetus that is overlying the pelvis',
            'The part of the fetus that is overlying the maternal umbilicus',
        ],
    },
    {
        'prompt': 'What structure is visible in blue and red in the image below?',
        'options': ['Umbilical Cord', 'Fetal Heart', 'Placenta', 'Cervix', 'Fetal Head'],
    },
    {
        'prompt': 'What best describes fetal lie?',
        'options': [
            'The axis of the fetus relative to the maternal spine',
            'The axis of the fetus relative to the maternal pelvis',
            'The part of the fetus that is overlying the maternal pelvis',
            'The axis of the fetus relative to the umbilical cord',
        ],
    },
    {
        'prompt': 'What ultrasound mode is generally used to evaluate fetal heart rate (seen in image below)?',
        'options': ['2 Dimensional (2D) Mode', 'Brightness (B) Mode', 'Color Doppler Mode', 'Power Doppler Mode', 'Motion (M) Mode'],
    },
]

OSCE_SECTIONS = [
    ('Image Optimization', [
        'Chooses correct preset',
        'Optimizes image depth',
        'Optimizes image gain',
    ]),
    ('Overview Scan/Fetal Number', [
        'Correctly performs Overview scan',
        'Accurately determines correct fetal number',
    ]),
    ('Fetal Presentation', [
        'Obtains and identifies fetal head correctly',
        'Accurately interprets fetal presentation',
    ]),
    ('Fetal Heart Rate', [
        'Obtains image of fetal heart (centered on screen, zoomed in)',
        'Accurately measures FHR using M-mode',
    ]),
    ('Placental Location', [
        'Correctly locates and identifies placenta',
        'Accurately determines presence/absence of placenta previa/low-lying placenta',
    ]),
    ('Amniotic Fluid Assessment using SDP Method', [
        'Correctly locates single deepest pocket with probe held vertically',
        'Accurately measures SDP without any obstructing structures',
    ]),
]

OSCE_COMMENT_DEFS = [
    ('Image Optimization', 'POC - OSCE - Image optimization comments'),
    ('Overview Scan/Fetal Number', 'POC - OSCE - Overview scan/fetal number comments'),
    ('Fetal Presentation', 'POC - OSCE - Fetal presentation comments'),
    ('Fetal Heart Rate', 'POC - OSCE - Fetal heart rate comments'),
    ('Placental Location', 'POC - OSCE - Placental location comments'),
    ('Amniotic Fluid Assessment using SDP Method', 'POC - OSCE - Amniotic fluid assessment comments'),
]

OSCE_FINAL_COMMENT_NAME = 'POC - OSCE - Final comments'


def load_env(path):
    env = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        k, v = line.split('=', 1)
        env[k] = v.strip().strip('"').strip("'")
    return env


ENVV = load_env(ENV)
BASE = ENVV['QA_DHIS2_URL'].rstrip('/')
AUTH = base64.b64encode(f"{ENVV['QA_DHIS2_USERNAME']}:{ENVV['QA_DHIS2_PASSWORD']}".encode()).decode()


def api_get(path, fields=None):
    api_base = BASE if BASE.endswith('/api') else BASE + '/api'
    url = f"{api_base}/{path.lstrip('/')}"
    if fields:
        url += '?' + urllib.parse.urlencode({'fields': fields})
    req = urllib.request.Request(url)
    req.add_header('Authorization', f'Basic {AUTH}')
    req.add_header('Accept', 'application/json')
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def api_post_metadata(payload, import_strategy='UPDATE'):
    api_base = BASE if BASE.endswith('/api') else BASE + '/api'
    url = f"{api_base}/metadata?importStrategy={import_strategy}&mergeMode=REPLACE"
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header('Authorization', f'Basic {AUTH}')
    req.add_header('Content-Type', 'application/json')
    req.add_header('Accept', 'application/json')
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def fetch_stage(stage_id):
    return api_get(
        f'programStages/{stage_id}.json',
        'id,name,programStageDataElements[sortOrder,dataElement[id,name,formName,valueType,optionSet[id,name,options[id,name,code,sortOrder]]]]',
    )


def save_backup(form_id, stem):
    data = api_get(f'dataEntryForms/{form_id}.json', 'id,name,htmlCode,lastUpdated,lastUpdatedBy')
    ts = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    path = OUT / f'{stem}_backup_pre_cleanup_{ts}.json'
    path.write_text(json.dumps(data, indent=2))
    return path


def token_id(stage_id, de_id):
    return f'{stage_id}-{de_id}-val'


def hidden_input(stage_id, de, visible_title=None):
    fid = token_id(stage_id, de['id'])
    raw_title = visible_title or de['id']
    title = html.escape(raw_title, quote=True)
    return f'<input id="{fid}" name="entryfield" class="entryfield tr-hidden-entry" title="{title}" value="" />'


def selector_group(stage_id, de):
    fid = token_id(stage_id, de['id'])
    options = sorted((de.get('optionSet') or {}).get('options', []), key=lambda x: x.get('sortOrder', 0))
    items = []
    for opt in options:
        code = html.escape(opt['code'], quote=True)
        label = html.escape(opt['name'])
        items.append(
            f'<label class="tr-choice"><input type="radio" name="tr_selector" value="{code}" onchange="trackerSetValue(\'{fid}\',\'{code}\')"><span>{label}</span></label>'
        )
    return hidden_input(stage_id, de, 'Test type') + f'<div class="tr-selector-row" data-for="{fid}">' + ''.join(items) + '</div>'


def mcq_group(stage_id, de, question_num, prompt, options, image_url=None):
    fid = token_id(stage_id, de['id'])
    prompt_html = html.escape(prompt)
    option_items = []
    for index, label in enumerate(options, start=1):
        value = str(index)
        option_items.append(
            f'<label class="tr-option"><input type="radio" name="tr_{de["id"]}" value="{value}" onchange="trackerSetValue(\'{fid}\',\'{value}\')"><span class="tr-option-num">{index}.</span><span>{html.escape(label)}</span></label>'
        )
    image_html = ''
    if image_url:
        image_html = (
            f'<div class="tr-image-wrap"><img class="tr-image" src="{html.escape(image_url, quote=True)}" '
            f'alt="Reference image for question {html.escape(question_num)}"></div>'
        )
    return (
        f'<tr data-source="{fid}"><td><div class="tr-question"><span class="tr-qprefix">{html.escape(question_num)}</span>'
        f'<div><div class="tr-qtext">{prompt_html}</div>{image_html}</div></div></td>'
        f'<td>{hidden_input(stage_id, de, prompt)}<div class="tr-options" data-for="{fid}">{"".join(option_items)}</div></td></tr>'
    )


def build_test_form(stage):
    stage_id = stage['id']
    rows = stage['programStageDataElements']
    selector = rows[0]['dataElement']
    pre_des = [row['dataElement'] for row in rows[1:11]]
    post_des = [row['dataElement'] for row in rows[11:21]]

    pre_rows = []
    post_rows = []
    for idx, spec in enumerate(TEST_QUESTION_BANK, start=1):
        pre_rows.append(mcq_group(stage_id, pre_des[idx - 1], f'{idx}.', spec['prompt'], spec['options'], spec.get('image_url')))
        post_rows.append(mcq_group(stage_id, post_des[idx - 1], f'{idx}.', spec['prompt'], spec['options'], spec.get('image_url')))

    return f"""<div class='tr-form'>
<style>
.tr-form{{font-family:Arial,sans-serif;line-height:1.45;color:#111827;max-width:1240px;margin:0 auto}}
.tr-head{{margin:0 0 6px 0;font-size:20px}}
.tr-sub{{margin:0 0 12px 0;color:#4b5563;font-size:12px}}
.tr-sec{{margin:0 0 16px 0;border:1px solid #d1d5db;border-radius:8px;overflow:hidden;background:#fff}}
.tr-sec h3{{margin:0;padding:10px 12px;background:#f3f4f6;font-size:14px;border-bottom:1px solid #e5e7eb}}
.tr-note{{font-size:12px;color:#4b5563;margin:8px 12px}}
.tr-table{{width:100%;border-collapse:collapse;table-layout:fixed}}
.tr-table th,.tr-table td{{padding:10px 12px;border-top:1px solid #eceff3;vertical-align:top}}
.tr-table th{{font-size:12px;background:#fafafa;text-align:left}}
.tr-table th:first-child,.tr-table td:first-child{{width:54%}}
.tr-table th:last-child,.tr-table td:last-child{{width:46%}}
.tr-question{{display:flex;gap:8px;align-items:flex-start}}
.tr-qprefix{{display:inline-block;min-width:30px;color:#6b7280;font-weight:700}}
.tr-qtext{{font-size:13px;font-weight:600}}
.tr-image-wrap{{margin-top:8px}}
.tr-image{{max-width:100%;height:auto;border:1px solid #d1d5db;border-radius:8px}}
.entryfield{{width:100%;min-height:32px;padding:6px 8px;border:1px solid #cbd5e1;border-radius:6px;box-sizing:border-box}}
.tr-hidden-entry{{position:absolute !important;left:-9999px !important;width:1px !important;height:1px !important;opacity:0 !important;pointer-events:none !important}}
.tr-selector-row{{display:flex;flex-wrap:wrap;gap:10px 18px}}
.tr-choice,.tr-option{{display:flex;align-items:flex-start;gap:8px;line-height:1.35}}
.tr-options{{display:grid;grid-template-columns:1fr;gap:8px}}
.tr-option{{padding:8px 10px;border:1px solid #e5e7eb;border-radius:8px;background:#fff}}
.tr-option-num{{display:inline-block;min-width:18px;color:#6b7280;font-weight:700}}
.tr-hidden{{display:none !important}}
@media (max-width: 900px){{.tr-table{{table-layout:auto}}}}
</style>
<h2 class='tr-head'>POCUS - Test</h2>
<p class='tr-sub'>Select pre-test or post test first. Only the matching question set should appear.</p>
<section class='tr-sec'>
<h3>Test Type</h3>
<div class='tr-note'>Choose the correct test before answering questions.</div>
<table class='tr-table'>
<thead><tr><th>Question</th><th>Answer</th></tr></thead>
<tbody><tr><td><div class='tr-question'><div class='tr-qtext'>Is this the pre-test or post test?</div></div></td><td>{selector_group(stage_id, selector)}</td></tr></tbody>
</table>
</section>
<section class='tr-sec tr-conditional' data-test-section='pre'>
<h3>Pre-test Questions</h3>
<div class='tr-note'>For each question, select one answer. For image-based questions, use the image shown with the item.</div>
<table class='tr-table'><thead><tr><th>Question</th><th>Answer</th></tr></thead><tbody>{''.join(pre_rows)}</tbody></table>
</section>
<section class='tr-sec tr-conditional' data-test-section='post'>
<h3>Post-test Questions</h3>
<div class='tr-note'>For each question, select one answer. For image-based questions, use the image shown with the item.</div>
<table class='tr-table'><thead><tr><th>Question</th><th>Answer</th></tr></thead><tbody>{''.join(post_rows)}</tbody></table>
</section>
<script type='text/javascript'>
function trackerDispatch(el){{
  try{{el.dispatchEvent(new Event('change',{{bubbles:true}}));}}catch(e){{var ev=document.createEvent('HTMLEvents');ev.initEvent('change',true,false);el.dispatchEvent(ev);}}
}}
function trackerSetValue(fieldId,value){{
  var input=document.getElementById(fieldId); if(!input){{return;}}
  input.value=value; trackerDispatch(input); setTimeout(trackerSyncVisibility,50);
}}
function trackerSyncChoices(){{
  var hidden=document.querySelectorAll('.tr-hidden-entry');
  for(var i=0;i<hidden.length;i++){{ 
    var field=hidden[i]; var value=(field.value||'').trim(); if(!value || value.charAt(0)=='['){{value='';}}
    var radios=document.querySelectorAll('[data-for=\"'+field.id+'\"] input[type=\"radio\"]');
    for(var j=0;j<radios.length;j++){{ radios[j].checked=(radios[j].value===value); }}
  }}
}}
function trackerSyncVisibility(){{
  var selector=document.getElementById('{token_id(stage_id, selector["id"])}');
  var mode=selector ? (selector.value||'').toLowerCase().trim() : '';
  var pre=document.querySelector('[data-test-section=\"pre\"]');
  var post=document.querySelector('[data-test-section=\"post\"]');
  if(pre){{pre.classList.toggle('tr-hidden', mode.indexOf('pre')===-1);}}
  if(post){{post.classList.toggle('tr-hidden', mode.indexOf('post')===-1);}}
}}
function trackerInit(){{trackerSyncChoices(); trackerSyncVisibility(); setInterval(trackerSyncVisibility,500);}}
if(document.readyState==='loading'){{document.addEventListener('DOMContentLoaded',trackerInit);}}else{{setTimeout(trackerInit,0);}}
</script>
</div>"""


def build_osce_form(stage):
    stage_id = stage['id']
    rows = stage['programStageDataElements']
    by_label = {row['dataElement']['name'].replace('POC - OSCE - ', ''): row['dataElement'] for row in rows}
    by_name = {row['dataElement']['name']: row['dataElement'] for row in rows}
    option_headers = [('2', 'Mastered (2 points)'), ('1', 'Proficient (1 point)'), ('0', 'Unsatisfactory (0 points)')]
    sections_html = []
    item_num = 1
    for heading, labels in OSCE_SECTIONS:
        body = []
        for label in labels:
            de = by_label[label]
            fid = token_id(stage_id, de['id'])
            radios = ''.join(
                f'<td class="osce-cell"><label class="osce-choice"><input type="radio" name="osce_{de["id"]}" value="{code}" onchange="trackerSetValue(\'{fid}\',\'{code}\')"></label></td>'
                for code, _ in option_headers
            )
            body.append(
                f'<tr data-source="{fid}"><td class="osce-label"><div class="tr-question"><span class="tr-qprefix">{item_num}.</span><span>{html.escape(label)}</span></div>{hidden_input(stage_id, de, label)}</td>{radios}</tr>'
            )
            item_num += 1
        comment_name = dict(OSCE_COMMENT_DEFS).get(heading)
        if comment_name and comment_name in by_name:
            comment_de = by_name[comment_name]
            comment_fid = token_id(stage_id, comment_de['id'])
            body.append(
                f'<tr data-source="{comment_fid}" class="osce-comment-row"><td colspan="4">'
                f'<label class="osce-comment-label" for="{comment_fid}">Comments</label>'
                f'<textarea id="{comment_fid}" name="entryfield" class="entryfield osce-comment-area" '
                f'title="{html.escape(comment_name, quote=True)}"></textarea></td></tr>'
            )
        header = ''.join(f'<th>{html.escape(title)}</th>' for _, title in option_headers)
        sections_html.append(
            f"<section class='tr-sec'><h3>{html.escape(heading)}</h3><table class='osce-table'><thead><tr><th class='osce-label-head'>Skill</th>{header}</tr></thead><tbody>{''.join(body)}</tbody></table></section>"
        )
    final_comment_html = ''
    final_comment_de = by_name.get(OSCE_FINAL_COMMENT_NAME)
    if final_comment_de:
        final_fid = token_id(stage_id, final_comment_de['id'])
        final_comment_html = (
            "<section class='tr-sec'><h3>Final Comments</h3>"
            "<div class='tr-note'>Use this space for overall feedback, follow-up points, or coaching notes.</div>"
            f"<div class='osce-final-wrap'><label class='osce-comment-label' for='{final_fid}'>Final comments</label>"
            f"<textarea id='{final_fid}' name='entryfield' class='entryfield osce-comment-area osce-final-area' "
            f"title='{html.escape(OSCE_FINAL_COMMENT_NAME, quote=True)}'></textarea></div></section>"
        )
    return f"""<div class='tr-form'>
<style>
.tr-form{{font-family:Arial,sans-serif;line-height:1.45;color:#111827;max-width:1240px;margin:0 auto}}
.tr-head{{margin:0 0 6px 0;font-size:20px}}
.tr-sub{{margin:0 0 12px 0;color:#4b5563;font-size:12px}}
.tr-sec{{margin:0 0 16px 0;border:1px solid #d1d5db;border-radius:8px;overflow:hidden;background:#fff}}
.tr-sec h3{{margin:0;padding:10px 12px;background:#f3f4f6;font-size:14px;border-bottom:1px solid #e5e7eb}}
.tr-note{{font-size:12px;color:#4b5563;margin:8px 12px}}
.tr-question{{display:flex;gap:8px;align-items:flex-start}}
.tr-qprefix{{display:inline-block;min-width:28px;color:#6b7280;font-weight:700}}
.entryfield{{width:100%;min-height:32px;padding:6px 8px;border:1px solid #cbd5e1;border-radius:6px;box-sizing:border-box}}
.tr-hidden-entry{{position:absolute !important;left:-9999px !important;width:1px !important;height:1px !important;opacity:0 !important;pointer-events:none !important}}
.osce-table{{width:100%;border-collapse:collapse;table-layout:fixed}}
.osce-table th,.osce-table td{{padding:10px 12px;border-top:1px solid #eceff3;vertical-align:middle}}
.osce-table th{{font-size:12px;background:#fafafa;text-align:center;line-height:1.3}}
.osce-label-head,.osce-label{{text-align:left !important;width:52%}}
.osce-choice{{display:flex;justify-content:center}}
.osce-cell{{text-align:center}}
.osce-comment-row td{{background:#f9fafb}}
.osce-comment-label{{display:block;margin:0 0 6px 0;font-size:12px;font-weight:700;color:#374151}}
.osce-comment-area{{min-height:86px;resize:vertical}}
.osce-final-wrap{{padding:12px}}
.osce-final-area{{min-height:120px}}
</style>
<h2 class='tr-head'>POCUS - OSCE Evaluation</h2>
<p class='tr-sub'>Grade each skill using the paper rubric: Mastered, Proficient, or Unsatisfactory.</p>
<div class='tr-note'>Instructor guidance: observe the participant, score each skill once, and use the same rubric as the paper OSCE form.</div>
{''.join(sections_html)}
{final_comment_html}
<script type='text/javascript'>
function trackerDispatch(el){{
  try{{el.dispatchEvent(new Event('change',{{bubbles:true}}));}}catch(e){{var ev=document.createEvent('HTMLEvents');ev.initEvent('change',true,false);el.dispatchEvent(ev);}}
}}
function trackerSetValue(fieldId,value){{
  var input=document.getElementById(fieldId); if(!input){{return;}}
  input.value=value; trackerDispatch(input);
}}
function trackerSyncChoices(){{
  var hidden=document.querySelectorAll('.tr-hidden-entry');
  for(var i=0;i<hidden.length;i++){{ 
    var field=hidden[i]; var value=(field.value||'').trim(); if(!value || value.charAt(0)=='['){{value='';}}
    var radios=document.querySelectorAll('input[name=\"osce_'+field.id.replace('{stage_id}-','').replace('-val','')+'\"]');
    for(var j=0;j<radios.length;j++){{ radios[j].checked=(radios[j].value===value); }}
  }}
}}
if(document.readyState==='loading'){{document.addEventListener('DOMContentLoaded',trackerSyncChoices);}}else{{setTimeout(trackerSyncChoices,0);}}
</script>
</div>"""


def main():
    test_stage = fetch_stage(TEST_STAGE_ID)
    osce_stage = fetch_stage(OSCE_STAGE_ID)
    test_html = build_test_form(test_stage)
    osce_html = build_osce_form(osce_stage)
    (OUT / 'tracker_test_form_rebuild_2026-03-12.html').write_text(test_html)
    (OUT / 'tracker_osce_form_rebuild_2026-03-12.html').write_text(osce_html)
    test_backup = save_backup(TEST_FORM_ID, 'tracker_test_form')
    osce_backup = save_backup(OSCE_FORM_ID, 'tracker_osce_form')
    payload = {'dataEntryForms': [
        {'id': TEST_FORM_ID, 'name': 'POCUS - Form - Pretest', 'htmlCode': test_html},
        {'id': OSCE_FORM_ID, 'name': 'POCUS - Form - OSCE Evaluation', 'htmlCode': osce_html},
    ]}
    result = api_post_metadata(payload, 'UPDATE')
    ts = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    result_path = OUT / f'tracker_form_rebuild_result_{ts}.json'
    result_path.write_text(json.dumps({
        'testBackup': str(test_backup),
        'osceBackup': str(osce_backup),
        'result': result,
    }, indent=2))
    print(result_path)


if __name__ == '__main__':
    main()
