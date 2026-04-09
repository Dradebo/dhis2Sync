#!/usr/bin/env python3
import base64
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/Users/sean/Documents/GitHub/dhis2Sync")
OUT = ROOT / "docs/seed-extracted/POCUS workbook_xlsx_xml"
ENV = ROOT / ".env.qa"

QMWS_FORM_ID = "iAx3uBlZHss"
QPS_FORM_ID = "SqSumwABrtB"
IPDCF_FORM_ID = "i0YZ6nO0lVd"
COURSE_FORM_ID = "uqS5woWHHXe"

COURSE_STAGE_ID = "IbTUtwOtAv9"

QMWS_SOURCE = OUT / "qmws_form_backup_pre_widget_rebuild_2026-03-12T11-34-25Z.json"
QPS_SOURCE = OUT / "qps_form_backup_pre_widget_rebuild_2026-03-12T11-34-23Z.json"
IPDCF_SOURCE = OUT / "ipdcf_form_live_2026-03-12.html"

FORM_IDS = [QMWS_FORM_ID, QPS_FORM_ID, IPDCF_FORM_ID, COURSE_FORM_ID]

IPDCF_TRUE_ONLY_CHECKBOX_IDS = [
    "RqrsstrADH8",
    "qmQ5s3rTka3",
    "zbccKoIO2YO",
    "b2ZTz4fNDb7",
    "XpQc4gy8JgO",
    "rROr1Y9FMBj",
    "zbQdVH7ehpG",
    "teUog6D2sLF",
    "vRLML4tslWe",
    "sLbVyZKEkTZ",
    "DxwV3pPbawu",
    "TVZjKFfvYeP",
    "UmV4wxeowN1",
    "ALX9YJi8Bmt",
    "chQmdIdv8DD",
    "y2ChfxvkPyS",
]

IPDCF_DELIVERY_MODE_IDS = [
    ("U3sQtkriN9m", "Spontaneous vaginal"),
    ("WEVaSX4NCgn", "Induced vaginal"),
    ("NCShMZGHwdH", "Planned cesarean"),
    ("LmPhd0drmHt", "Emergent cesarean"),
]

COURSE_SENTIMENT = [
    ("1", "Strongly disagree"),
    ("2", "Disagree"),
    ("3", "Neutral"),
    ("4", "Agree"),
    ("5", "Strongly agree"),
]


def load_env(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k] = v.strip().strip('"').strip("'")
    return env


ENVV = load_env(ENV)
BASE = ENVV["QA_DHIS2_URL"].rstrip("/")
if BASE.endswith("/api"):
    BASE = BASE[:-4]
AUTH = base64.b64encode(f"{ENVV['QA_DHIS2_USERNAME']}:{ENVV['QA_DHIS2_PASSWORD']}".encode()).decode()


def api_get(path: str, fields: str | None = None) -> dict:
    url = f"{BASE}/api/{path.lstrip('/')}"
    if fields:
        url += "?" + urllib.parse.urlencode({"fields": fields})
    req = urllib.request.Request(url)
    req.add_header("Authorization", f"Basic {AUTH}")
    req.add_header("Accept", "application/json")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def api_post_metadata(payload: dict) -> dict:
    url = f"{BASE}/api/metadata?importStrategy=UPDATE&mergeMode=REPLACE"
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST")
    req.add_header("Authorization", f"Basic {AUTH}")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def backup_live_forms() -> Path:
    fields = (
        "id,name,htmlCode,lastUpdated,lastUpdatedBy[id,name],"
        "publicAccess,externalAccess,"
        "userGroupAccesses[id,access,userGroup[id,name]],"
        "userAccesses[id,access,user[id,name]]"
    )
    payload = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "forms": [api_get(f"dataEntryForms/{form_id}.json", fields) for form_id in FORM_IDS],
    }
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    path = OUT / f"in_scope_event_forms_backup_{stamp}.json"
    path.write_text(json.dumps(payload, indent=2))
    return path


def build_form_payload(form_id: str, html: str) -> dict:
    current = api_get(
        f"dataEntryForms/{form_id}.json",
        "id,name,publicAccess,externalAccess,userGroupAccesses[id,access,userGroup[id,name]],userAccesses[id,access,user[id,name]]",
    )
    return {
        "id": form_id,
        "name": current.get("name") or "",
        "htmlCode": html,
        "publicAccess": current.get("publicAccess"),
        "externalAccess": current.get("externalAccess"),
        "userGroupAccesses": current.get("userGroupAccesses") or [],
        "userAccesses": current.get("userAccesses") or [],
    }


def load_json_html(path: Path) -> str:
    obj = json.loads(path.read_text())
    html = obj.get("htmlCode") or ""
    if not html:
        raise RuntimeError(f"No htmlCode found in {path}")
    return html


def replace_once(html: str, old: str, new: str) -> str:
    if old not in html:
        raise RuntimeError(f"Expected snippet not found: {old[:80]}")
    return html.replace(old, new, 1)


def patch_quant_html(html: str) -> str:
    hidden_css_old = ".qx-hidden-entry{position:absolute !important;left:-9999px !important;width:1px !important;height:1px !important;opacity:0 !important;pointer-events:none !important}"
    hidden_css_new = (
        ".qx-hidden-entry{position:absolute !important;left:-9999px !important;width:1px !important;height:1px !important;opacity:0 !important;pointer-events:none !important}"
        '.qx-hidden-entry[class*="ViewModeFieldCustomForm_defaultCustomContainer"]{position:static !important;left:auto !important;width:100% !important;height:auto !important;opacity:1 !important;pointer-events:none !important;overflow:visible !important;border:0 !important;padding:0 !important;background:transparent !important;min-height:0 !important}'
        '.qx-hidden-entry[class*="ViewModeFieldCustomForm_defaultCustomContainer"] .jss214{color:#111827;font-size:13px;line-height:1.35}'
    )
    if hidden_css_old not in html:
        raise RuntimeError("Expected quantitative hidden-entry css not found")
    html = html.replace(hidden_css_old, hidden_css_new, 1)
    html = replace_once(
        html,
        "</style>",
        """
.qx-radio-row,
.qx-check-item,
.qx-matrix-wrap{display:none !important}
.qx-radio-row.qx-proxy-live{display:grid !important}
.qx-check-item.qx-proxy-live{display:flex !important}
.qx-matrix-wrap.qx-proxy-live{display:block !important}
</style>""",
    )
    html = html.replace('<div class="qx-radio-row"', '<div class="qx-radio-row" style="display:none"', 200)
    html = html.replace('class="qx-check-item"', 'class="qx-check-item" style="display:none"', 200)
    html = html.replace('<div class="qx-matrix-wrap"', '<div class="qx-matrix-wrap" style="display:none"', 200)
    new_script = """
<script type="text/javascript">
function pocusQuantDispatch(el){
  try{el.dispatchEvent(new Event('input',{bubbles:true}));}catch(e){}
  try{el.dispatchEvent(new Event('change',{bubbles:true}));}catch(e){var ev=document.createEvent('HTMLEvents');ev.initEvent('change',true,false);el.dispatchEvent(ev);}
}
function pocusQuantReactSelectProps(root){
  if(!root){return null;}
  var nodes=[root];
  var descendants=root.querySelectorAll('*');
  for(var di=0;di<descendants.length;di++){ nodes.push(descendants[di]); }
  for(var i=0;i<nodes.length;i++){
    var node=nodes[i];
    var keys=Object.keys(node);
    for(var j=0;j<keys.length;j++){
      var key=keys[j];
      if(key.indexOf('__reactInternalInstance')!==0){continue;}
      var fiber=node[key];
      var hops=0;
      while(fiber && hops<25){
        var stateNode=fiber.stateNode;
        if(stateNode && stateNode.props && typeof stateNode.props.onChange==='function' && Array.isArray(stateNode.props.options)){
          return stateNode.props;
        }
        fiber=fiber.return;
        hops++;
      }
    }
  }
  return null;
}
function pocusQuantActualValue(fieldId){
  var root=document.getElementById(fieldId); if(!root){return '';}
  if(/^(INPUT|TEXTAREA|SELECT)$/.test(root.tagName)){ return (root.value||'').trim(); }
  var deId=fieldId.split('-')[1] || '';
  var radios=root.querySelectorAll('input[type="radio"][name="'+deId+'"]');
  for(var i=0;i<radios.length;i++){ if(radios[i].checked){ return radios[i].value || ''; } }
  var checks=root.querySelectorAll('input[type="checkbox"][name="'+deId+'"]');
  if(checks.length){ return checks[0].checked ? (checks[0].value || 'true') : ''; }
  var props=pocusQuantReactSelectProps(root);
  if(props){
    var value=props.value;
    if(Array.isArray(value)){ return value.length && value[0] && value[0].value ? value[0].value : ''; }
    if(value && typeof value==='object' && value.value!==undefined){ return value.value || ''; }
    return value || '';
  }
  return '';
}
function pocusQuantSetActualValue(fieldId,value){
  var root=document.getElementById(fieldId); if(!root){return false;}
  if(/^(INPUT|TEXTAREA|SELECT)$/.test(root.tagName)){
    root.value=value || '';
    pocusQuantDispatch(root);
    return true;
  }
  var deId=fieldId.split('-')[1] || '';
  var radios=root.querySelectorAll('input[type="radio"][name="'+deId+'"]');
  if(radios.length){
    for(var i=0;i<radios.length;i++){
      if(radios[i].value===value){
        radios[i].checked=true;
        radios[i].click();
        pocusQuantDispatch(radios[i]);
        return true;
      }
    }
  }
  var checks=root.querySelectorAll('input[type="checkbox"][name="'+deId+'"]');
  if(checks.length){
    checks[0].checked=!!value;
    pocusQuantDispatch(checks[0]);
    return true;
  }
  var props=pocusQuantReactSelectProps(root);
  if(props){
    if(value===null || value===undefined || value===''){
      props.onChange(null);
      return true;
    }
    var options=props.options || [];
    var normalized=String(value).toLowerCase();
    for(var j=0;j<options.length;j++){
      var option=options[j];
      if(option && (option.value===value || option.label===value || String(option.value).toLowerCase()===normalized || String(option.label).toLowerCase()===normalized)){
        props.onChange(option);
        return true;
      }
    }
  }
  return false;
}
function pocusQuantSet(fieldId,value){
  pocusQuantSetActualValue(fieldId,value);
  setTimeout(pocusQuantSyncValues,25);
  setTimeout(pocusQuantSyncVisibility,50);
}
function pocusQuantToggle(fieldId,checked){
  pocusQuantSetActualValue(fieldId,checked ? 'true' : '');
  setTimeout(pocusQuantSyncValues,25);
  setTimeout(pocusQuantSyncVisibility,50);
}
function pocusQuantEnsureDisplay(anchor, className){
  if(!anchor){return null;}
  var next=anchor.nextElementSibling;
  while(next){
    if(next.classList && next.classList.contains(className)){ return next; }
    next=next.nextElementSibling;
  }
  var display=document.createElement('div');
  display.className=className;
  display.style.cssText='margin-top:6px;font-size:12px;color:#4b5563;line-height:1.35;';
  anchor.insertAdjacentElement('afterend', display);
  return display;
}
function pocusQuantSetDisplay(anchor, className, text){
  var display=pocusQuantEnsureDisplay(anchor, className);
  if(!display){return;}
  display.textContent=text || '';
  display.style.display=text ? '' : 'none';
}
function pocusQuantShowProxies(){
  var radioRows=document.querySelectorAll('.qx-radio-row');
  for(var i=0;i<radioRows.length;i++){ radioRows[i].classList.add('qx-proxy-live'); radioRows[i].style.display='grid'; }
  var checkItems=document.querySelectorAll('.qx-check-item');
  for(var j=0;j<checkItems.length;j++){ checkItems[j].classList.add('qx-proxy-live'); checkItems[j].style.display='flex'; }
  var matrixWraps=document.querySelectorAll('.qx-matrix-wrap');
  for(var k=0;k<matrixWraps.length;k++){ matrixWraps[k].classList.add('qx-proxy-live'); matrixWraps[k].style.display='block'; }
}
function pocusQuantRadioLabel(row, value){
  if(!row || !value){return '';}
  var radios=row.querySelectorAll('input[type="radio"]');
  for(var i=0;i<radios.length;i++){
    if(radios[i].value===value){
      var label=radios[i].closest('label');
      var span=label ? label.querySelector('span') : null;
      return span ? span.textContent.trim() : value;
    }
  }
  return value;
}
function pocusQuantMatrixLabel(row){
  if(!row){return '';}
  var checked=row.querySelector('.qx-matrix-cell input[type="radio"]:checked');
  if(!checked){return '';}
  var cell=checked.closest('td');
  var table=row.closest('table');
  var headerRow=table ? table.querySelector('thead tr') : null;
  if(!cell || !headerRow){return checked.value || '';}
  var index=Array.prototype.indexOf.call(cell.parentNode.children, cell);
  var head=headerRow.children[index];
  return head ? head.textContent.trim() : (checked.value || '');
}
function pocusQuantSyncValues(){
  var hidden=document.querySelectorAll('.qx-hidden-entry');
  for(var i=0;i<hidden.length;i++){
    var field=hidden[i];
    var value=(pocusQuantActualValue(field.id)||'').trim();
    if(!value || value.charAt(0)=='['){ value=''; }
    var radioRow=document.querySelector('.qx-radio-row[data-for="'+field.id+'"]');
    var radios=document.querySelectorAll('.qx-radio-row[data-for="'+field.id+'"] input[type="radio"]');
    for(var j=0;j<radios.length;j++){ radios[j].checked=(radios[j].value===value); }
    pocusQuantSetDisplay(radioRow, 'qx-value-display', pocusQuantRadioLabel(radioRow, value));
    var matrixRow=document.querySelector('tr[data-source="'+field.id+'"]');
    var matrix=document.querySelectorAll('tr[data-source="'+field.id+'"] input[type="radio"]');
    for(var m=0;m<matrix.length;m++){ matrix[m].checked=(matrix[m].value===value); }
    pocusQuantSetDisplay(matrixRow ? matrixRow.querySelector('.qx-matrix-wrap') : null, 'qx-matrix-value-display', pocusQuantMatrixLabel(matrixRow));
    var checkItem=document.querySelector('.qx-check-item[data-for="'+field.id+'"]');
    var checks=document.querySelectorAll('.qx-check-item[data-for="'+field.id+'"] input[type="checkbox"]');
    for(var k=0;k<checks.length;k++){ checks[k].checked=(value.toLowerCase()==='true'); }
    pocusQuantSetDisplay(checkItem, 'qx-check-value-display', value.toLowerCase()==='true' ? 'Selected' : 'Not selected');
  }
}
function pocusQuantSyncVisibility(){
  var rows=document.querySelectorAll('[data-source]');
  for(var i=0;i<rows.length;i++){
    var row=rows[i]; var sourceId=row.getAttribute('data-source'); if(!sourceId){continue;}
    var src=document.getElementById(sourceId); if(!src){continue;}
    var hidden=false;
    if(/^(INPUT|TEXTAREA|SELECT)$/.test(src.tagName)){
      var cs=window.getComputedStyle(src); hidden=(cs.display==='none' || cs.visibility==='hidden');
    }
    row.style.display=hidden ? 'none' : '';
  }
}
function pocusQuantBind(){
  var radioRows=document.querySelectorAll('.qx-radio-row[data-for]');
  for(var i=0;i<radioRows.length;i++){
    var row=radioRows[i];
    var inputs=row.querySelectorAll('input[type="radio"]');
    for(var j=0;j<inputs.length;j++){
      if(inputs[j].dataset.pocusBound==='true'){continue;}
      inputs[j].dataset.pocusBound='true';
      inputs[j].addEventListener('change', function(evt){
        if(this.checked){ pocusQuantSet(this.closest('.qx-radio-row').getAttribute('data-for'), this.value); }
      });
    }
  }
  var matrixRows=document.querySelectorAll('tr[data-source]');
  for(var m=0;m<matrixRows.length;m++){
    var matrixInputs=matrixRows[m].querySelectorAll('.qx-matrix-cell input[type="radio"]');
    for(var n=0;n<matrixInputs.length;n++){
      if(matrixInputs[n].dataset.pocusBound==='true'){continue;}
      matrixInputs[n].dataset.pocusBound='true';
      matrixInputs[n].addEventListener('change', function(evt){
        if(this.checked){
          var row=this.closest('tr[data-source]');
          if(row){ pocusQuantSet(row.getAttribute('data-source'), this.value); }
        }
      });
    }
  }
  var checks=document.querySelectorAll('.qx-check-item[data-for] input[type="checkbox"]');
  for(var k=0;k<checks.length;k++){
    if(checks[k].dataset.pocusBound==='true'){continue;}
    checks[k].dataset.pocusBound='true';
    checks[k].addEventListener('change', function(evt){
      pocusQuantToggle(this.closest('.qx-check-item').getAttribute('data-for'), this.checked);
    });
  }
}
function pocusQuantInit(){ pocusQuantShowProxies(); pocusQuantBind(); pocusQuantSyncValues(); pocusQuantSyncVisibility(); setInterval(pocusQuantSyncVisibility,500); }
if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',pocusQuantInit);}else{setTimeout(pocusQuantInit,0);}
</script>
"""
    pattern = re.compile(
        r"<script type=\"text/javascript\">\s*function pocusQuantDispatch\(el\)\{.*?function pocusQuantInit\(\)\{.*?</script>",
        re.S,
    )
    if not pattern.search(html):
        raise RuntimeError("Expected quantitative widget script not found")
    return pattern.sub(new_script, html, count=1)


def inject_ipdcf_assets(html: str) -> str:
    style = """
.ipd-hidden-entry{position:absolute !important;left:-9999px !important;width:1px !important;height:1px !important;opacity:0 !important;pointer-events:none !important}
.ipd-hidden-entry[class*="ViewModeFieldCustomForm_defaultCustomContainer"]{position:static !important;left:auto !important;width:100% !important;height:auto !important;opacity:1 !important;pointer-events:none !important;overflow:visible !important;border:0 !important;padding:0 !important;background:transparent !important;min-height:0 !important}
.ipd-hidden-entry[class*="ViewModeFieldCustomForm_defaultCustomContainer"] .jss214{color:#111827;font-size:13px;line-height:1.35}
.ipd-choice{display:flex;align-items:flex-start;gap:8px;font-size:13px;line-height:1.35}
.ipd-choice input{margin-top:2px;transform:scale(1.04)}
.ipd-radio-list{display:none;grid-template-columns:1fr;gap:8px}
.ipd-radio-list.ipd-proxy-live{display:grid}
.ipd-bool-row{display:none;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px 12px}
.ipd-bool-row.ipd-proxy-live{display:grid}
.ipd-value-display{margin-top:6px;font-size:12px;color:#4b5563;line-height:1.35}
"""
    script = """
<script type="text/javascript">
function ipdcfDispatch(el){
  try{el.dispatchEvent(new Event('input',{bubbles:true}));}catch(e){}
  try{el.dispatchEvent(new Event('change',{bubbles:true}));}catch(e){var ev=document.createEvent('HTMLEvents');ev.initEvent('change',true,false);el.dispatchEvent(ev);}
}
function ipdcfReactSelectProps(root){
  if(!root){return null;}
  var nodes=[root];
  var descendants=root.querySelectorAll('*');
  for(var di=0;di<descendants.length;di++){ nodes.push(descendants[di]); }
  for(var i=0;i<nodes.length;i++){
    var node=nodes[i];
    var keys=Object.keys(node);
    for(var j=0;j<keys.length;j++){
      var key=keys[j];
      if(key.indexOf('__reactInternalInstance')!==0){continue;}
      var fiber=node[key];
      var hops=0;
      while(fiber && hops<25){
        var stateNode=fiber.stateNode;
        if(stateNode && stateNode.props && typeof stateNode.props.onChange==='function' && Array.isArray(stateNode.props.options)){
          return stateNode.props;
        }
        fiber=fiber.return;
        hops++;
      }
    }
  }
  return null;
}
function ipdcfActualValue(fieldId){
  var root=document.getElementById(fieldId); if(!root){return '';}
  if(/^(INPUT|TEXTAREA|SELECT)$/.test(root.tagName)){ return (root.value||'').trim(); }
  var deId=fieldId.split('-')[1] || '';
  var radios=root.querySelectorAll('input[type="radio"][name="'+deId+'"]');
  for(var i=0;i<radios.length;i++){ if(radios[i].checked){ return radios[i].value || ''; } }
  var checks=root.querySelectorAll('input[type="checkbox"][name="'+deId+'"]');
  if(checks.length){ return checks[0].checked ? (checks[0].value || 'true') : ''; }
  var props=ipdcfReactSelectProps(root);
  if(props){
    var value=props.value;
    if(Array.isArray(value)){ return value.length && value[0] && value[0].value ? value[0].value : ''; }
    if(value && typeof value==='object' && value.value!==undefined){ return value.value || ''; }
    return value || '';
  }
  return '';
}
function ipdcfSetActualValue(fieldId,value){
  var root=document.getElementById(fieldId); if(!root){return false;}
  if(/^(INPUT|TEXTAREA|SELECT)$/.test(root.tagName)){
    root.value=value || '';
    ipdcfDispatch(root);
    return true;
  }
  var deId=fieldId.split('-')[1] || '';
  var radios=root.querySelectorAll('input[type="radio"][name="'+deId+'"]');
  if(radios.length){
    for(var i=0;i<radios.length;i++){
      if(radios[i].value===value){
        radios[i].checked=true;
        radios[i].click();
        ipdcfDispatch(radios[i]);
        return true;
      }
    }
  }
  var checks=root.querySelectorAll('input[type="checkbox"][name="'+deId+'"]');
  if(checks.length){
    checks[0].checked=!!value;
    checks[0].click();
    ipdcfDispatch(checks[0]);
    return true;
  }
  var props=ipdcfReactSelectProps(root);
  if(props){
    if(value===null || value===undefined || value===''){
      props.onChange(null);
      return true;
    }
    var options=props.options || [];
    var normalized=String(value).toLowerCase();
    for(var j=0;j<options.length;j++){
      var option=options[j];
      if(option && (option.value===value || option.label===value || String(option.value).toLowerCase()===normalized || String(option.label).toLowerCase()===normalized)){
        props.onChange(option);
        return true;
      }
    }
  }
  return false;
}
function ipdcfSetValue(fieldId,value){
  ipdcfSetActualValue(fieldId,value);
  setTimeout(ipdcfSync,50);
}
function ipdcfSetTrueOnly(fieldId,checked){
  ipdcfSetActualValue(fieldId,checked ? 'true' : '');
  setTimeout(ipdcfSync,50);
}
function ipdcfSetDelivery(selectedId){
  var ids=['tT75nSXNpoz-U3sQtkriN9m-val','tT75nSXNpoz-WEVaSX4NCgn-val','tT75nSXNpoz-NCShMZGHwdH-val','tT75nSXNpoz-LmPhd0drmHt-val'];
  for(var i=0;i<ids.length;i++){
    ipdcfSetActualValue(ids[i], ids[i]===selectedId ? 'true' : '');
  }
  setTimeout(ipdcfSync,50);
}
function ipdcfSetDisplay(fieldId, text){
  var display=document.querySelector('.ipd-value-display[data-for-display="'+fieldId+'"]');
  if(!display){return;}
  display.textContent=text || '';
  display.style.display=text ? '' : 'none';
}
function ipdcfShowProxies(){
  var boolRows=document.querySelectorAll('.ipd-bool-row');
  for(var i=0;i<boolRows.length;i++){ boolRows[i].classList.add('ipd-proxy-live'); boolRows[i].style.display='grid'; }
  var radioLists=document.querySelectorAll('.ipd-radio-list');
  for(var j=0;j<radioLists.length;j++){ radioLists[j].classList.add('ipd-proxy-live'); radioLists[j].style.display='grid'; }
}
function ipdcfBind(){
  var rows=document.querySelectorAll('.ipd-bool-row[data-for]');
  for(var i=0;i<rows.length;i++){
    var row=rows[i];
    var checks=row.querySelectorAll('input[type="checkbox"]');
    for(var j=0;j<checks.length;j++){
      if(checks[j].dataset.pocusBound==='true'){continue;}
      checks[j].dataset.pocusBound='true';
      checks[j].addEventListener('change', function(evt){
        ipdcfSetTrueOnly(this.closest('.ipd-bool-row').getAttribute('data-for'), this.checked);
      });
    }
    var radios=row.querySelectorAll('input[type="radio"]');
    for(var k=0;k<radios.length;k++){
      if(radios[k].dataset.pocusBound==='true'){continue;}
      radios[k].dataset.pocusBound='true';
      radios[k].addEventListener('change', function(evt){
        if(this.checked){ ipdcfSetValue(this.closest('.ipd-bool-row').getAttribute('data-for'), this.value); }
      });
    }
  }
  var delivery=document.querySelectorAll('.ipd-delivery-radio[data-target]');
  for(var n=0;n<delivery.length;n++){
    if(delivery[n].dataset.pocusBound==='true'){continue;}
    delivery[n].dataset.pocusBound='true';
    delivery[n].addEventListener('change', function(evt){
      if(this.checked){ ipdcfSetDelivery(this.getAttribute('data-target')); }
    });
  }
}
function ipdcfSync(){
  var boolRows=document.querySelectorAll('.ipd-bool-row[data-for]');
  for(var i=0;i<boolRows.length;i++){
    var row=boolRows[i];
    var fieldId=row.getAttribute('data-for');
    var raw=ipdcfActualValue(fieldId);
    var value=(raw||'').trim().toLowerCase();
    var checks=row.querySelectorAll('input[type="checkbox"]');
    for(var j=0;j<checks.length;j++){ checks[j].checked=(value==='true'); }
    var radios=row.querySelectorAll('input[type="radio"]');
    for(var k=0;k<radios.length;k++){ radios[k].checked=(radios[k].value===raw); }
    if(checks.length){
      ipdcfSetDisplay(fieldId, value==='true' ? 'Selected' : 'Not selected');
    }else if(radios.length){
      ipdcfSetDisplay(fieldId, raw || '');
    }
  }
  var delivery=document.querySelectorAll('.ipd-delivery-radio');
  for(var n=0;n<delivery.length;n++){
    var targetId=delivery[n].getAttribute('data-target');
    delivery[n].checked=(ipdcfActualValue(targetId)||'').trim().toLowerCase()==='true';
    if(delivery[n].checked){
      var label=delivery[n].closest('label');
      var text=label ? label.textContent.trim() : 'Selected';
      ipdcfSetDisplay(targetId, text);
    }
  }
  var q9Field=document.getElementById('tT75nSXNpoz-N1S9F9bfIST-val');
  var q9Value=(ipdcfActualValue('tT75nSXNpoz-N1S9F9bfIST-val')||'').trim().toLowerCase();
  var section=q9Field ? q9Field.closest('section.pocus-sec') : null;
  if(section){
    var table=section.querySelector('table.pocus-table');
    var tbody=table ? table.querySelector('tbody') : null;
    if(tbody){
      var show=q9Value==='yes';
      var rows=tbody.querySelectorAll('tr');
      for(var r=0;r<rows.length;r++){
        var row=rows[r];
        var text=(row.textContent||'').replace(/\\s+/g,' ').trim();
        var dependent=(
          text.indexOf('Complete items 9a to 9d')>=0 ||
          text.indexOf('9a.')>=0 ||
          text.indexOf('9b.')>=0 ||
          text.indexOf('9c.')>=0 ||
          text.indexOf('9d.')>=0
        );
        if(dependent){ row.style.display=show ? '' : 'none'; }
      }
    }
  }
}
function ipdcfInit(){ ipdcfShowProxies(); ipdcfBind(); ipdcfSync(); }
if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',ipdcfInit);}else{setTimeout(ipdcfInit,0);}
</script>
"""
    html = replace_once(html, "</style>", f"{style}\n</style>")
    html = replace_once(html, "<h2", f"{script}\n<h2")
    return html


def checkbox_widget(field_id: str, label: str) -> str:
    full_id = f"tT75nSXNpoz-{field_id}-val"
    return (
        f'<input class="entryfield ipd-hidden-entry" id="{full_id}" name="entryfield" '
        f'title="{label}" value="" />'
        f'<div class="ipd-bool-row" data-for="{full_id}" style="display:none">'
        f'<label class="ipd-choice"><input type="checkbox" onchange="ipdcfSetTrueOnly(\'{full_id}\',this.checked)"><span>Selected</span></label>'
        f'</div><div class="ipd-value-display" data-for-display="{full_id}"></div>'
    )


def yes_no_widget(field_id: str, label: str) -> str:
    full_id = f"tT75nSXNpoz-{field_id}-val"
    return (
        f'<input class="entryfield ipd-hidden-entry" id="{full_id}" name="entryfield" '
        f'title="{label}" value="" />'
        f'<div class="ipd-bool-row" data-for="{full_id}" style="display:none">'
        f'<label class="ipd-choice"><input type="radio" name="ipd_{field_id}" value="Yes" onchange="ipdcfSetValue(\'{full_id}\',\'Yes\')"><span>Yes</span></label>'
        f'<label class="ipd-choice"><input type="radio" name="ipd_{field_id}" value="No" onchange="ipdcfSetValue(\'{full_id}\',\'No\')"><span>No</span></label>'
        f'</div><div class="ipd-value-display" data-for-display="{full_id}"></div>'
    )


def delivery_radio_widget(field_id: str, label: str) -> str:
    full_id = f"tT75nSXNpoz-{field_id}-val"
    return (
        f'<input class="entryfield ipd-hidden-entry" id="{full_id}" name="entryfield" '
        f'title="{label}" value="" />'
        f'<div class="ipd-bool-row" style="display:none">'
        f'<label class="ipd-choice"><input class="ipd-delivery-radio" data-target="{full_id}" type="radio" name="ipd_delivery_mode" onchange="ipdcfSetDelivery(\'{full_id}\')"><span>Select</span></label>'
        f'</div><div class="ipd-value-display" data-for-display="{full_id}"></div>'
    )


def clean_ipdcf_html() -> str:
    html = IPDCF_SOURCE.read_text()
    html = html.replace("POCUS - Individual Patient Data Collection Form", "POC - Individual Patient Data Collection Form")
    html = html.replace(
        "If yes, complete items 9a to 9d below.",
        "Complete items 9a to 9d only when an ultrasound is documented in the chart.",
    )
    html = html.replace(
        "Answer Yes or No, then complete items 9a to 9d only when the answer is Yes and ultrasound information is documented in the chart.",
        "Complete items 9a to 9d only when the chart documents a pregnancy-related ultrasound during this pregnancy. If no ultrasound is documented, leave items 9a to 9d blank.",
    )
    html = html.replace(
        "If yes: how many ultrasounds did the patient obtain during this pregnancy?",
        "How many ultrasounds did the patient obtain during this pregnancy?",
    )
    html = html.replace(
        "If yes: what was the gestational age of the first ultrasound during this pregnancy?",
        "What was the gestational age of the first ultrasound during this pregnancy?",
    )
    html = html.replace(
        "If yes: Were any of the following complications found on the ultrasound(s)? If there was a complication, complete the row that corresponds to the patient’s complication in the table below, as well as item d at the bottom. If not, leave the table and item d blank.",
        "Were any of the following complications found on the ultrasound(s)? If there was a complication, complete the row that corresponds to the patient's complication in the table below, as well as item 9d at the bottom. If not, leave the table and item 9d blank.",
    )
    html = inject_ipdcf_assets(html)

    html = replace_once(
        html,
        '<input class="entryfield" id="tT75nSXNpoz-N1S9F9bfIST-val" name="entryfield" title="POC - IPDCF - 9. Pregnancy-related ultrasound received" value="[ POC - IPDCF - 9. Pregnancy-related ultrasound received ]" />',
        yes_no_widget("N1S9F9bfIST", "POC - IPDCF - 9. Pregnancy-related ultrasound received"),
    )

    for field_id in IPDCF_TRUE_ONLY_CHECKBOX_IDS:
        pattern = re.compile(
            rf'<input class="entryfield" id="tT75nSXNpoz-{field_id}-val" name="entryfield" title="([^"]+)" value="\[[^"]*\]" ?/>'
        )
        match = pattern.search(html)
        if not match:
            raise RuntimeError(f"Checkbox source not found for {field_id}")
        html = html[: match.start()] + checkbox_widget(field_id, match.group(1)) + html[match.end() :]

    for field_id, _label in IPDCF_DELIVERY_MODE_IDS:
        pattern = re.compile(
            rf'<input class="entryfield" id="tT75nSXNpoz-{field_id}-val" name="entryfield" title="([^"]+)" value="\[[^"]*\]" ?/>'
        )
        match = pattern.search(html)
        if not match:
            raise RuntimeError(f"Delivery mode source not found for {field_id}")
        html = html[: match.start()] + delivery_radio_widget(field_id, match.group(1)) + html[match.end() :]

    return html


def build_course_html() -> str:
    stage = api_get(
        f"programStages/{COURSE_STAGE_ID}.json",
        "id,name,programStageDataElements[sortOrder,dataElement[id,name,formName]]",
    )
    rows = sorted(stage.get("programStageDataElements") or [], key=lambda row: row.get("sortOrder") or 0)
    css = """
<style>
.pocus-form{font-family:Arial,sans-serif;line-height:1.45;color:#111827;max-width:1180px;margin:0 auto}
.pocus-head{margin:0 0 6px 0;font-size:20px}
.pocus-sub{margin:0 0 14px 0;color:#4b5563;font-size:12px}
.pocus-sec{margin:0 0 16px 0;border:1px solid #d1d5db;border-radius:8px;overflow:visible;background:#fff}
.pocus-sec h3{margin:0;padding:10px 12px;background:#f3f4f6;font-size:14px;border-bottom:1px solid #e5e7eb}
.pocus-table{width:100%;border-collapse:collapse;table-layout:fixed}
.pocus-table td,.pocus-table th{padding:8px 10px;border-top:1px solid #eceff3;vertical-align:top}
.pocus-table th{font-size:12px;background:#fafafa;text-align:left}
.pocus-q{display:flex;gap:8px;align-items:flex-start;font-size:13px;font-weight:600;line-height:1.45}
.pocus-qprefix{display:inline-block;min-width:40px;color:#6b7280;font-weight:700}
.ca-hidden-entry{position:absolute !important;left:-9999px !important;width:1px !important;height:1px !important;opacity:0 !important;pointer-events:none !important}
.ca-hidden-entry[class*="ViewModeFieldCustomForm_defaultCustomContainer"]{position:static !important;left:auto !important;width:100% !important;height:auto !important;opacity:1 !important;pointer-events:none !important;overflow:visible !important;border:0 !important;padding:0 !important;background:transparent !important;min-height:0 !important}
.ca-hidden-entry[class*="ViewModeFieldCustomForm_defaultCustomContainer"] .jss214{color:#111827;font-size:13px;line-height:1.35}
.ca-radio-row{display:none;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px 8px}
.ca-radio-row.ca-proxy-live{display:grid}
.ca-choice{display:flex;flex-direction:column;align-items:center;justify-content:flex-start;gap:6px;border:1px solid #dbe3ea;border-radius:8px;padding:8px 6px;min-height:78px;text-align:center;font-size:11px;line-height:1.25;background:#fff}
.ca-choice input{transform:scale(1.04)}
.ca-value-display{margin-top:8px;font-size:12px;color:#4b5563;line-height:1.35}
.ca-col-question{width:42%}
.ca-col-response{width:58%}
@media (max-width: 900px){
  .ca-radio-row.ca-proxy-live{grid-template-columns:1fr}
  .ca-choice{min-height:auto;align-items:flex-start;text-align:left}
}
</style>
"""
    script = """
<script type="text/javascript">
function pocusCourseDispatch(el){
  try{el.dispatchEvent(new Event('input',{bubbles:true}));}catch(e){}
  try{el.dispatchEvent(new Event('change',{bubbles:true}));}catch(e){var ev=document.createEvent('HTMLEvents');ev.initEvent('change',true,false);el.dispatchEvent(ev);}
}
function pocusCourseReactSelectProps(root){
  if(!root){return null;}
  var nodes=[root];
  var descendants=root.querySelectorAll ? root.querySelectorAll('*') : [];
  for(var di=0;di<descendants.length;di++){ nodes.push(descendants[di]); }
  for(var i=0;i<nodes.length;i++){
    var node=nodes[i];
    var keys=Object.keys(node);
    for(var j=0;j<keys.length;j++){
      var key=keys[j];
      if(key.indexOf('__reactInternalInstance')!==0){continue;}
      var fiber=node[key];
      var hops=0;
      while(fiber && hops<25){
        var stateNode=fiber.stateNode;
        if(stateNode && stateNode.props && typeof stateNode.props.onChange==='function' && Array.isArray(stateNode.props.options)){
          return stateNode.props;
        }
        fiber=fiber.return;
        hops++;
      }
    }
  }
  return null;
}
function pocusCourseActualValue(fieldId){
  var root=document.getElementById(fieldId); if(!root){return '';}
  if(/^(INPUT|TEXTAREA|SELECT)$/.test(root.tagName)){ return (root.value||'').trim(); }
  var deId=fieldId.split('-')[1] || '';
  var radios=root.querySelectorAll('input[type="radio"][name="'+deId+'"]');
  if(!radios.length){ radios=document.querySelectorAll('input[type="radio"][name="'+deId+'"]'); }
  for(var i=0;i<radios.length;i++){ if(radios[i].checked){ return radios[i].value || ''; } }
  var props=pocusCourseReactSelectProps(root);
  if(!props){ props=pocusCourseReactSelectProps(document.querySelector('[data-test="form-field-'+deId+'"]')); }
  if(props){
    var value=props.value;
    if(Array.isArray(value)){ return value.length && value[0] && value[0].value ? value[0].value : ''; }
    if(value && typeof value==='object' && value.value!==undefined){ return value.value || ''; }
    return value || '';
  }
  return '';
}
function pocusCourseSetActualValue(fieldId,value){
  var root=document.getElementById(fieldId);
  var deId=fieldId.split('-')[1] || '';
  if(!root){ root=document.querySelector('[data-test="form-field-'+deId+'"]'); }
  if(!root){return false;}
  if(/^(INPUT|TEXTAREA|SELECT)$/.test(root.tagName)){
    root.value=value || '';
    pocusCourseDispatch(root);
    return true;
  }
  var radios=root.querySelectorAll('input[type="radio"][name="'+deId+'"]');
  if(!radios.length){ radios=document.querySelectorAll('input[type="radio"][name="'+deId+'"]'); }
  if(radios.length){
    for(var i=0;i<radios.length;i++){
      if(radios[i].value===value){
        radios[i].checked=true;
        radios[i].click();
        pocusCourseDispatch(radios[i]);
        return true;
      }
    }
  }
  var props=pocusCourseReactSelectProps(root);
  if(props){
    if(value===null || value===undefined || value===''){
      props.onChange(null);
      return true;
    }
    var options=props.options || [];
    var normalized=String(value).toLowerCase();
    for(var j=0;j<options.length;j++){
      var option=options[j];
      if(option && (option.value===value || option.label===value || String(option.value).toLowerCase()===normalized || String(option.label).toLowerCase()===normalized)){
        props.onChange(option);
        return true;
      }
    }
  }
  return false;
}
function pocusCourseSet(fieldId,value){
  pocusCourseSetActualValue(fieldId,value);
  setTimeout(pocusCourseSync,25);
}
function pocusCourseDisplay(row, value){
  if(!row){return;}
  var display=row.nextElementSibling;
  if(!display || !display.classList || !display.classList.contains('ca-value-display')){
    display=document.createElement('div');
    display.className='ca-value-display';
    row.insertAdjacentElement('afterend', display);
  }
  var label='';
  var radios=row.querySelectorAll('input[type="radio"]');
  for(var i=0;i<radios.length;i++){
    if(radios[i].value===value){
      var container=radios[i].closest('label');
      var span=container ? container.querySelector('span') : null;
      label=span ? span.textContent.trim() : value;
      break;
    }
  }
  display.textContent=label || '';
  display.style.display=label ? '' : 'none';
}
function pocusCourseShowProxies(){
  var rows=document.querySelectorAll('.ca-radio-row');
  for(var i=0;i<rows.length;i++){ rows[i].classList.add('ca-proxy-live'); rows[i].style.display='grid'; }
}
function pocusCourseBind(){
  var rows=document.querySelectorAll('.ca-radio-row[data-for]');
  for(var i=0;i<rows.length;i++){
    var row=rows[i];
    var inputs=row.querySelectorAll('input[type="radio"]');
    for(var j=0;j<inputs.length;j++){
      if(inputs[j].dataset.pocusBound==='true'){continue;}
      inputs[j].dataset.pocusBound='true';
      inputs[j].addEventListener('change', function(evt){
        if(this.checked){ pocusCourseSet(this.closest('.ca-radio-row').getAttribute('data-for'), this.value); }
      });
    }
  }
}
function pocusCourseSync(){
  var hidden=document.querySelectorAll('.ca-hidden-entry');
  for(var i=0;i<hidden.length;i++){
    var field=hidden[i];
    var value=(pocusCourseActualValue(field.id)||'').trim();
    var row=document.querySelector('.ca-radio-row[data-for="'+field.id+'"]');
    var radios=document.querySelectorAll('.ca-radio-row[data-for="'+field.id+'"] input[type="radio"]');
    for(var j=0;j<radios.length;j++){ radios[j].checked=(radios[j].value===value); }
    pocusCourseDisplay(row, value);
  }
}
function pocusCourseInit(){ pocusCourseShowProxies(); pocusCourseBind(); pocusCourseSync(); }
if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',pocusCourseInit);}else{setTimeout(pocusCourseInit,0);}
</script>
"""
    parts = [
        "<div class='pocus-form'>",
        css,
        script,
        "<h2 class='pocus-head'>POC - Course Assessment</h2>",
        "<p class='pocus-sub'>Course feedback form with a visible 1-5 Likert response scale.</p>",
        "<section class='pocus-sec'>",
        "<h3>Course Feedback</h3>",
        "<table class='pocus-table'>",
        "<thead><tr><th class='ca-col-question'>Question</th><th class='ca-col-response'>Response</th></tr></thead>",
        "<tbody>",
    ]
    for index, row in enumerate(rows, start=1):
        de = row.get("dataElement") or {}
        de_id = de.get("id")
        question = (de.get("formName") or de.get("name") or "").strip()
        if not de_id or not question:
            continue
        field_id = f"{COURSE_STAGE_ID}-{de_id}-val"
        options = "".join(
            f"<label class='ca-choice'><input type='radio' name='ca_{de_id}' value='{code}' "
            f"onchange=\"pocusCourseSet('{field_id}','{code}')\"><span>{label}</span></label>"
            for code, label in COURSE_SENTIMENT
        )
        parts.append(
            "<tr>"
            f"<td><div class='pocus-q'><span class='pocus-qprefix'>{index}.</span><span>{question}</span></div></td>"
            f"<td><input id=\"{field_id}\" name=\"entryfield\" class=\"entryfield ca-hidden-entry\" title=\"{question}\" value=\"\" />"
            f"<div class='ca-radio-row' data-for='{field_id}' style='display:none'>{options}</div><div class='ca-value-display'></div></td>"
            "</tr>"
        )
    parts.extend(["</tbody></table>", "</section>", "</div>"])
    return "".join(parts)


def verify_form(form_id: str) -> dict:
    live = api_get(f"dataEntryForms/{form_id}.json", "id,name,htmlCode,lastUpdated")
    html = live.get("htmlCode") or ""
    field_ids = re.findall(r'id=["\']([A-Za-z][A-Za-z0-9]{10}(?:-[A-Za-z][A-Za-z0-9]{10})?-val)["\']', html)
    return {
        "name": live.get("name") or "",
        "lastUpdated": live.get("lastUpdated") or "",
        "renderedFields": len(field_ids),
        "hasQuantWidgets": "qx-radio-row" in html or "qx-matrix-table" in html,
        "hasIpdcfWidgets": "ipd-bool-row" in html or "ipd-delivery-radio" in html,
        "hasCourseWidgets": "ca-radio-row" in html,
    }


def main() -> None:
    backup_path = backup_live_forms()
    qmws_html = patch_quant_html(load_json_html(QMWS_SOURCE))
    qps_html = patch_quant_html(load_json_html(QPS_SOURCE))
    ipdcf_html = clean_ipdcf_html()
    course_html = build_course_html()

    payload = {
        "dataEntryForms": [
            build_form_payload(QMWS_FORM_ID, qmws_html),
            build_form_payload(QPS_FORM_ID, qps_html),
            build_form_payload(IPDCF_FORM_ID, ipdcf_html),
            build_form_payload(COURSE_FORM_ID, course_html),
        ]
    }
    result = api_post_metadata(payload)
    verification = {form_id: verify_form(form_id) for form_id in FORM_IDS}

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    result_path = OUT / f"in_scope_event_forms_result_{stamp}.json"
    result_path.write_text(
        json.dumps(
            {
                "timestampUtc": stamp,
                "instance": BASE,
                "backup": str(backup_path),
                "result": result,
                "verification": verification,
                "sources": {
                    "qmws": str(QMWS_SOURCE),
                    "qps": str(QPS_SOURCE),
                    "ipdcf": str(IPDCF_SOURCE),
                    "course": "generated from live stage metadata",
                },
                "protectedSurfacesTouched": [
                    "question numbering/order",
                    "section layout",
                    "entry field alignment",
                    "entry field presentation/widget type",
                    "IPDCF guidance wording",
                ],
                "userApprovalInThread": True,
            },
            indent=2,
        )
    )
    print(result_path)


if __name__ == "__main__":
    main()
