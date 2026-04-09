#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


MWLB_DATASET_ID = "cvbuXhPaoXv"
USLB_DATASET_ID = "kiRLtIkWxiT"
MWLB_FORM_ID = "imVxeoNYbsK"
USLB_FORM_ID = "X8MJWt6fcjM"
ARTIFACT_DIR = Path("docs/seed-extracted/POCUS workbook_xlsx_xml")


class Api:
    def __init__(self, base_url: str, username: str, password: str, timeout: int = 120):
        base = base_url.rstrip("/")
        if base.endswith("/api"):
            base = base[:-4]
        token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        self.base = base
        self.headers = {
            "Authorization": f"Basic {token}",
            "Accept": "application/json",
        }
        self.timeout = timeout

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> tuple[int, Any]:
        if path.startswith("http://") or path.startswith("https://"):
            url = path
        else:
            url = f"{self.base}/api/{path.lstrip('/')}"
        headers = dict(self.headers)
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, headers=headers, method=method.upper(), data=data)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                status = getattr(resp, "status", 200)
        except urllib.error.HTTPError as exc:  # type: ignore[attr-defined]
            raw = exc.read().decode("utf-8", errors="replace")
            status = exc.code
        try:
            return status, json.loads(raw)
        except Exception:
            return status, raw

    def get(self, path: str) -> tuple[int, Any]:
        return self.request("GET", path)

    def post(self, path: str, payload: dict[str, Any]) -> tuple[int, Any]:
        return self.request("POST", path, payload)


def now_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def load_config(path: str) -> tuple[str, str, str]:
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    base = os.getenv("QA_DHIS2_URL", cfg.get("base_url", "")).strip()
    username = os.getenv("QA_DHIS2_USERNAME", cfg.get("username", "")).strip()
    password = os.getenv("QA_DHIS2_PASSWORD", cfg.get("password", "")).strip()
    if not base or not username or not password:
        raise SystemExit("Missing DHIS2 credentials")
    return base, username, password


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").replace("\xa0", " ")).strip()


def esc(value: str) -> str:
    return html.escape(clean_text(value))


def fetch_dataset(api: Api, dataset_id: str) -> dict[str, Any]:
    fields = (
        "id,name,shortName,periodType,organisationUnits[id],"
        "publicAccess,externalAccess,"
        "userGroupAccesses[id,access,userGroup[id,name]],"
        "userAccesses[id,access,user[id,name]],"
        "dataEntryForm[id,name,htmlCode,lastUpdated,lastUpdatedBy[id,name]],"
        "sections[id,name,sortOrder,dataElements[id,name,formName,shortName,valueType,"
        "categoryCombo[id,name,categoryOptionCombos[id,name]]]],"
        "dataSetElements[dataElement[id,name,formName,shortName,valueType,"
        "categoryCombo[id,name,categoryOptionCombos[id,name]]]]"
    )
    status, payload = api.get(f"dataSets/{dataset_id}.json?fields={urllib.parse.quote(fields, safe='[],=')}")
    if status != 200 or not isinstance(payload, dict):
        raise SystemExit(f"Failed to fetch dataset {dataset_id}: HTTP {status}")
    return payload


def fetch_form(api: Api, form_id: str) -> dict[str, Any]:
    fields = (
        "id,name,htmlCode,lastUpdated,lastUpdatedBy[id,name],"
        "publicAccess,externalAccess,"
        "userGroupAccesses[id,access,userGroup[id,name]],"
        "userAccesses[id,access,user[id,name]]"
    )
    status, payload = api.get(f"dataEntryForms/{form_id}.json?fields={urllib.parse.quote(fields, safe='[],=')}")
    if status != 200 or not isinstance(payload, dict):
        raise SystemExit(f"Failed to fetch dataEntryForm {form_id}: HTTP {status}")
    return payload


def coc_map(de: dict[str, Any]) -> dict[str, str]:
    out: dict[str, str] = {}
    for coc in ((de.get("categoryCombo") or {}).get("categoryOptionCombos") or []):
        out[clean_text(coc.get("name", "")).lower()] = coc["id"]
    return out


def coc_display_map(de: dict[str, Any]) -> dict[str, str]:
    out: dict[str, str] = {}
    for coc in ((de.get("categoryCombo") or {}).get("categoryOptionCombos") or []):
        out[clean_text(coc.get("name", "")).lower()] = clean_text(coc.get("name", ""))
    return out


def pick_coc_id(cocs: dict[str, str], *needles: str) -> str:
    for needle in needles:
        exact = cocs.get(needle.lower())
        if exact:
            return exact
    for name, coc_id in cocs.items():
        if all(part.lower() in name for part in needles):
            return coc_id
    for name, coc_id in cocs.items():
        if needles and needles[0].lower() in name:
            return coc_id
    joined = ", ".join(sorted(cocs))
    raise KeyError(f"Unable to resolve category option combo from [{joined}] using {needles}")


def find_de(dataset: dict[str, Any], de_id: str) -> dict[str, Any]:
    for item in dataset.get("dataSetElements") or []:
        de = item.get("dataElement") or {}
        if de.get("id") == de_id:
            return de
    raise KeyError(de_id)


def input_cell(field_id: str, label: str, klass: str = "entryfield") -> str:
    return (
        f"<input id=\"{field_id}\" name=\"entryfield\" class=\"{esc(klass)}\" "
        f"title=\"{esc(label)}\" value=\"\" placeholder=\"\" />"
    )


def mwlb_css() -> str:
    return """
.pocus-form{font-family:Arial,sans-serif;line-height:1.45;color:#1f2933;max-width:1020px;margin:0 auto}
.pocus-head{margin:0 0 6px 0;font-size:20px;color:#1f2933}
.pocus-sub{display:none}
.pocus-sec{margin:0 0 16px 0;border:1px solid #d8dfdb;border-radius:8px;overflow:hidden;background:#fff;box-shadow:0 1px 2px rgba(15,23,42,.04)}
.pocus-sec h3{margin:0;padding:10px 12px;background:#eef2ef;font-size:14px;color:#24323d;border-bottom:1px solid #dce4df}
.pocus-instr{font-size:12px;color:#55626d;margin:8px 12px}
.pocus-table{width:100%;border-collapse:collapse}
.pocus-table td,.pocus-table th{padding:10px 12px;border-top:1px solid #eceff3;vertical-align:middle}
.pocus-table th{font-size:12px;background:#f8faf9;text-align:left;color:#33424d}
.pocus-table tbody tr:not(.pocus-group-header):hover td{background-color:#eef3f7;transition:background-color .15s ease}
.col-question{width:75%}
.col-response{width:25%;text-align:right}
.pocus-q{display:flex;gap:8px;align-items:baseline;font-size:13px;font-weight:600;color:#24323d}
.pocus-qprefix{display:inline-block;min-width:32px;color:#697782;font-weight:700}
.pocus-subrow .pocus-qprefix{color:#9ca3af}
.summary-stack{display:grid;gap:14px;padding:0 12px 12px}
.summary-card{border:1px solid #e1e8ee;border-radius:8px;overflow:visible;background:#fbfcfd}
.summary-card-head{margin:0;padding:10px 12px;background:#f3f7f5;border-bottom:1px solid #e1e8ee}
.summary-card-body{padding:0 12px 12px}
.summary-table{width:100%;border-collapse:collapse;table-layout:fixed}
.summary-table th,.summary-table td{padding:7px 8px;border:1px solid #e6ecf1;vertical-align:middle}
.summary-table th{background:#f8faf9;color:#31414d;font-size:11px;text-align:center;line-height:1.15}
.summary-table td:first-child{font-weight:600;text-align:left;background:#fff}
.summary-row-label{min-width:230px}
.summary-group-row td{background:#eef3f0;font-size:11px;font-weight:700;color:#31414d;text-transform:uppercase;letter-spacing:.02em}
.summary-blank{background:#fff}
.summary-input{width:100%;min-height:32px;padding:5px 8px;border:1px solid #cbd5e1;border-radius:6px;text-align:center;box-sizing:border-box;min-width:0}
.pair-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;padding:0 12px 12px;align-items:stretch;grid-auto-rows:1fr}
.pair-card{border:1px solid #e1e8ee;border-radius:8px;overflow:visible;background:#fbfcfd;display:flex;flex-direction:column;height:100%}
.pair-card-head{margin:0;padding:10px 12px;background:#f3f7f5;border-bottom:1px solid #e1e8ee;min-height:96px;display:flex;align-items:flex-start}
.pair-card-head .pocus-q{font-size:12px;line-height:1.2;word-break:break-word}
.pair-card-body{padding:0 12px 12px;flex:1;display:flex;align-items:stretch}
.pair-card .summary-table td:first-child{width:70%}
.matrix-shell{padding:0 12px 12px}
.matrix-wrap{border:1px solid #e1e8ee;border-radius:8px;overflow:hidden;background:#fbfcfd}
.matrix-table{width:100%;border-collapse:collapse;table-layout:fixed}
.matrix-table th,.matrix-table td{padding:6px 6px;border:1px solid #e6ecf1;vertical-align:middle}
.matrix-table th{background:#f8faf9;color:#31414d;font-size:11px;text-align:center;line-height:1.15}
.matrix-row-label{font-weight:600;text-align:left;background:#fff;width:60%}
.matrix-section-row td{background:#eef3f0;font-size:11px;font-weight:700;color:#31414d;text-transform:uppercase;letter-spacing:.02em}
.matrix-input{width:100%;min-height:30px;padding:5px 8px;border:1px solid #cbd5e1;border-radius:6px;text-align:center;box-sizing:border-box}
.matrix-muted{background:#eef3f0;color:#94a3b8;text-align:center;font-size:11px}
.entryfield{width:92px;min-height:30px;padding:5px 8px;border:1px solid #cbd5e1;border-radius:6px;box-sizing:border-box;text-align:center}
""".strip()


def uslb_css() -> str:
    return """
.pocus-form{font-family:Arial,sans-serif;line-height:1.45;color:#1f2933;max-width:1020px;margin:0 auto}
.pocus-head{margin:0 0 6px 0;font-size:20px;color:#1f2933}
.pocus-sub{display:none}
.pocus-sec{margin:0 0 16px 0;border:1px solid #d8dfdb;border-radius:8px;overflow:hidden;background:#fff;box-shadow:0 1px 2px rgba(15,23,42,.04)}
.pocus-sec h3{margin:0;padding:10px 12px;background:#eef2ef;font-size:14px;color:#24323d;border-bottom:1px solid #dce4df}
.pocus-instr{font-size:12px;color:#55626d;margin:8px 12px}
.pocus-table{width:100%;border-collapse:collapse}
.pocus-table td,.pocus-table th{padding:10px 12px;border-top:1px solid #eceff3;vertical-align:middle}
.pocus-table th{font-size:12px;background:#f8faf9;text-align:left;color:#33424d}
.pocus-table tbody tr:not(.pocus-group-header):hover td{background-color:#eef3f7;transition:background-color .15s ease}
.col-question{width:75%}
.col-response{width:25%;text-align:right}
.pocus-q{display:flex;gap:8px;align-items:baseline;font-size:13px;font-weight:600;color:#24323d}
.pocus-qprefix{display:inline-block;min-width:32px;color:#697782;font-weight:700}
.pocus-sub-item td:first-child{padding-left:48px;font-size:13px;color:#3a4752}
.entryfield{width:108px;min-height:32px;padding:5px 8px;border:1px solid #cbd5e1;border-radius:6px;text-align:center;box-sizing:border-box}
.matrix-input{width:52px;min-height:28px;padding:4px 4px;border:1px solid #cbd5e1;border-radius:5px;text-align:center;font-size:11px;box-sizing:border-box}
.summary-table{width:100%;border-collapse:collapse}
.summary-table th,.summary-table td{padding:9px 10px;border:1px solid #e6ecf1;vertical-align:middle}
.summary-table th{background:#f8faf9;color:#31414d;font-size:11px;text-align:center}
.summary-table td:first-child{font-weight:600;text-align:left;background:#fbfcfb}
.summary-input{width:92px;min-height:30px;padding:5px 8px;border:1px solid #cbd5e1;border-radius:6px;text-align:center;box-sizing:border-box}
.summary-row-label{min-width:220px}
.summary-stack{display:grid;gap:14px;padding:0 12px 12px}
.matrix-shell{padding:0 10px 12px}
.matrix-note{display:none}
.matrix-table-wrap{max-width:100%;position:relative;border:1px solid #e1e8ee;border-radius:8px;background:#fbfcfd}
.matrix-table{border-collapse:collapse;width:100%;table-layout:fixed}
.matrix-table th{font-size:10px;background:#f8faf9;text-align:center;padding:6px 3px;border:1px solid #e6ecf1;vertical-align:bottom;line-height:1.1;color:#31414d}
.matrix-table td{padding:5px 3px;border:1px solid #e6ecf1;vertical-align:middle;font-size:11px;text-align:center}
.sticky-col{background:#f8faf9;border-right:2px solid #cbd5e1;text-align:left !important;font-weight:600;font-size:11px;padding-left:8px !important;color:#24323d;width:118px;min-width:118px}
.matrix-table tbody tr:hover td{background-color:#eef3f7;transition:background-color .15s ease}
.th-group{border-bottom:1px solid #d4ddd8 !important}
.anc-mw-lbl{font-size:9px;color:#697782}
""".strip()


def render_q(prefix: str, label: str, subrow: bool = False) -> str:
    cls = "pocus-q pocus-subrow" if subrow else "pocus-q"
    prefix_html = f"<span class='pocus-qprefix'>{esc(prefix)}</span>" if clean_text(prefix) else ""
    return (
        f"<div class='{cls}'>"
        f"{prefix_html}"
        f"<span>{esc(label)}</span>"
        "</div>"
    )


def matrix_header_cell(label: str) -> str:
    left, right = [clean_text(part) for part in label.split(",", 1)]
    return (
        "<div class='pocus-col-head'>"
        f"<span class='pocus-col-loc'>{esc(left)}</span>"
        f"<span class='pocus-col-detail'>{esc(right)}</span>"
        "</div>"
    )


def split_location_complication(label: str) -> tuple[str, str]:
    left, right = [clean_text(part) for part in label.split(",", 1)]
    return left, right


def build_mwlb_html(dataset: dict[str, Any]) -> tuple[str, list[str]]:
    vaginal = find_de(dataset, "teJ972S0TMK")
    planned = find_de(dataset, "L8dC1ZxCqkt")
    emergent = find_de(dataset, "Qt1gQGIBwdZ")
    pph = find_de(dataset, "ZWzSFoybB5S")
    nicu = find_de(dataset, "MWoF3Rv4tJ7")

    vag_cocs = coc_map(vaginal)
    planned_cocs = coc_map(planned)
    emergent_cocs = coc_map(emergent)
    planned_rows = [
        ("Repeat cesarean (patient had previous cesarean, desires repeat)", "qdIOjyS257k"),
        ("Discovery of placenta previa (stable patient, prior to labor)", "LDdj4hRrsXM"),
        ("Discovery of fetal malpresentation (stable patient, prior to labor)", "h9Cqq99qW46"),
        ("Multiple gestations (stable patient, prior to labor)", "LV9gEjbalq7"),
        ("Medical indication for scheduled cesarean (preeclampsia, gestational diabetes, uterine anomaly etc.)", "WfYJN1JQiVG"),
        ("Other", "gQshcTRaSd4"),
    ]
    emergent_rows = [
        ("Fetal distress (or abnormal fetal heart rate)", "qiGZ3eTvYTT"),
        ("Discovery of placenta previa (unstable patient, or in labor)", "ypzZEi8g6Nt"),
        ("Placental abruption", "ocPxYBF2qKC"),
        ("3rd trimester bleeding of unknown reason", "AtxUwayveg8"),
        ("Labor failure to progress", "UbPkQZ0IKsf"),
        ("Prolapse umbilical cord", "TtO4pOmPG2s"),
        ("Multiple gestations (unstable patient, or in labor)", "PChCAxdDVYL"),
        ("Discovery of fetal malpresentation (unstable patient, or in labor)", "j66Tw0T2vEM"),
        ("Shoulder dystocia", "xHwqzby5aqn"),
        ("Severe preeclampsia", "t0CYRpiifWZ"),
        ("Uterine rupture", "YRO20vnpAoy"),
        ("Other", "FjG0ceMrEfy"),
    ]

    fields: list[str] = []
    lines = [
        "<div class='pocus-form'>",
        "<style>",
        mwlb_css(),
        "</style>",
        f"<h2 class='pocus-head'>{esc(dataset['name'])}</h2>",
        "<p class='pocus-sub'>POCUS - Maternity Ward Logbook</p>",
        "<section class='pocus-sec'>",
        "<h3>Question 1</h3>",
        "<div class='summary-stack'>",
    ]

    preterm_id = f"{vaginal['id']}-{vag_cocs['preterm']}-val"
    nonpreterm_id = f"{vaginal['id']}-{vag_cocs['non preterm']}-val"
    fields.extend([preterm_id, nonpreterm_id])
    lines.extend([
        "<section class='summary-card'>",
        f"<div class='summary-card-head'>{render_q('', 'How many vaginal deliveries were performed?')}</div>",
        "<div class='summary-card-body'>",
        "<table class='summary-table'>",
        "<colgroup><col style='width:72%'><col style='width:28%'></colgroup>",
        "<tbody>",
        f"<tr><td class='summary-row-label'>Pre-term</td><td>{input_cell(preterm_id, 'Pre-term', klass='summary-input')}</td></tr>",
        f"<tr><td class='summary-row-label'>Non-preterm</td><td>{input_cell(nonpreterm_id, 'Non-preterm', klass='summary-input')}</td></tr>",
        "</tbody>",
        "</table>",
        "</div>",
        "</section>",
    ])

    # Cesarean matrix combines the paper prompts into one visual block.
    matrix_rows: list[str] = []
    for section_label, rows, target_col in [
        ("Planned cesareans", planned_rows, "planned"),
        ("Emergent cesareans", emergent_rows, "emergent"),
    ]:
        matrix_rows.append(
            f"<tr class='summary-group-row'><td colspan='3'>{esc(section_label)}</td></tr>"
        )
        for label, coc_id in rows:
            field_id = f"{planned['id'] if target_col == 'planned' else emergent['id']}-{coc_id}-val"
            fields.append(field_id)
            planned_cell = (
                f"<td><input id=\"{field_id}\" name=\"entryfield\" class=\"matrix-input\" title=\"{esc(label)}\" value=\"\" placeholder=\"\" /></td>"
                if target_col == 'planned'
                else "<td class='matrix-muted' aria-hidden='true'>&nbsp;</td>"
            )
            emergent_cell = (
                f"<td><input id=\"{field_id}\" name=\"entryfield\" class=\"matrix-input\" title=\"{esc(label)}\" value=\"\" placeholder=\"\" /></td>"
                if target_col == 'emergent'
                else "<td class='matrix-muted' aria-hidden='true'>&nbsp;</td>"
            )
            matrix_rows.append(
                "<tr>"
                f"<td class='matrix-row-label'>{esc(label)}</td>"
                f"{planned_cell}"
                f"{emergent_cell}"
                "</tr>"
            )

    lines.extend([
        "</div>",
        "</section>",
        "<section class='pocus-sec'>",
        "<h3>Question 2. Cesareans</h3>",
        "<section class='summary-card'>",
        "<div class='summary-card-head'>Cesarean reasons</div>",
        "<div class='summary-card-body'>",
        "<div class='matrix-shell'>",
        "<div class='matrix-wrap'>",
        "<table class='matrix-table'>",
        "<thead>",
        "<tr><th class='matrix-row-label'>Reason for cesarean</th><th>Planned</th><th>Emergent</th></tr>",
        "</thead>",
        "<tbody>",
        *matrix_rows,
        "</tbody>",
        "</table>",
        "</div>",
        "</div>",
        "</div>",
        "</section>",
        "</section>",
        "<section class='pocus-sec'>",
        "<h3>Question 3. Post-partum hemorrhages</h3>",
        "<section class='summary-card'>",
    ])
    pph_label = clean_text(pph.get("formName") or pph["name"])
    pph_field_id = f"{pph['id']}-HllvX50cXC0-val"
    fields.append(pph_field_id)
    lines.extend([
        f"<div class='summary-card-head'>{pph_label}</div>",
        "<div class='summary-card-body'>",
        "<table class='summary-table'>",
        "<colgroup><col style='width:72%'><col style='width:28%'></colgroup>",
        "<tbody>",
        f"<tr><td class='summary-row-label'>{pph_label}</td><td>{input_cell(pph_field_id, pph_label, klass='summary-input')}</td></tr>",
        "</tbody>",
        "</table>",
        "</div>",
        "</section>",
        "</section>",
        "<section class='pocus-sec'>",
        "<h3>Question 4. NICU admissions</h3>",
        "<section class='summary-card'>",
    ])
    nicu_label = clean_text(nicu.get("formName") or nicu["name"])
    nicu_field_id = f"{nicu['id']}-HllvX50cXC0-val"
    fields.append(nicu_field_id)
    lines.extend([
        f"<div class='summary-card-head'>{nicu_label}</div>",
        "<div class='summary-card-body'>",
        "<table class='summary-table'>",
        "<colgroup><col style='width:72%'><col style='width:28%'></colgroup>",
        "<tbody>",
        f"<tr><td class='summary-row-label'>{nicu_label}</td><td>{input_cell(nicu_field_id, nicu_label, klass='summary-input')}</td></tr>",
        "</tbody>",
        "</table>",
        "</div>",
        "</section>",
        "</section>",
        "</div>",
    ])
    return "\n".join(lines), fields


def build_uslb_html(dataset: dict[str, Any]) -> tuple[str, list[str]]:
    total_scans = find_de(dataset, "OtspK3Hb14g")
    referrals_any = find_de(dataset, "AAEyjGeJDBp")
    ref_specialist_anc = find_de(dataset, "G8h6umGmXGL")
    ref_hospital_anc = find_de(dataset, "iUbiSmdmCgX")
    ref_imaging_anc = find_de(dataset, "mUHRP9lUz2u")
    ref_specialist_mw = find_de(dataset, "PQ7eKB7mmyP")
    ref_hospital_mw = find_de(dataset, "nbFsoEW6DVs")
    ref_imaging_mw = find_de(dataset, "o5guhet8rw2")
    combined_due = find_de(dataset, "NmLvCcKZ1Wf")
    combined_other = find_de(dataset, "Wf6PYx6L8RX")
    matrix_rows = [
        find_de(dataset, "kI4LTYZQWhc"),
        find_de(dataset, "hXRzid66BUw"),
        find_de(dataset, "bw7Bywc9LFT"),
        find_de(dataset, "kh18gdWtwXT"),
        find_de(dataset, "noe76vlG8kd"),
        find_de(dataset, "KVAHfYPLeLR"),
    ]

    scan_cocs = coc_map(total_scans)
    matrix_cocs = coc_map(matrix_rows[0])
    due_cocs = coc_map(combined_due)
    other_cocs = coc_map(combined_other)

    referral_order = [
        ("Referral to hospital", ref_hospital_anc, ref_hospital_mw),
        ("Referral to specialist physician at clinic", ref_specialist_anc, ref_specialist_mw),
        ("Referral for additional imaging", ref_imaging_anc, ref_imaging_mw),
    ]
    cesarean_order = [
        ("Due to ultrasound scan finding", combined_due, due_cocs),
        ("Other cesarean", combined_other, other_cocs),
    ]
    grouped_complications = [
        ("Abnormal amniotic fluid volume", {"antenatal clinic": "antenatal clinic, abnormal amniotic fluid volume", "maternity ward": "maternity ward, abnormal amniotic fluid volume"}),
        ("Abnormal fetal heart rate", {"antenatal clinic": "antenatal clinic, abnormal fetal heart rate", "maternity ward": "maternity ward, abnormal fetal heart rate"}),
        ("Fetal malpresentation", {"antenatal clinic": "antenatal clinic, fetal malpresentation", "maternity ward": "maternity ward, fetal malpresentation"}),
        ("Low-lying placenta", {"antenatal clinic": "antenatal clinic, low-lying placenta", "maternity ward": "maternity ward, low-lying placenta"}),
        ("Placental previa", {"antenatal clinic": "antenatal clinic, placental previa", "maternity ward": "maternity ward, placental previa"}),
        ("Multiple gestations", {"antenatal clinic": "antenatal clinic, multiple gestations", "maternity ward": "maternity ward, multiple gestations"}),
    ]
    matrix_row_defs = [
        ("Total Detected", matrix_rows[5]),
        ("Referral (Hospital)", matrix_rows[1]),
        ("Referral (Specialist)", matrix_rows[0]),
        ("Referral (Imaging)", matrix_rows[2]),
        ("Planned Cesarean", matrix_rows[3]),
        ("Emergent Cesarean", matrix_rows[4]),
    ]

    fields: list[str] = []
    lines = [
        "<div class='pocus-form'>",
        "<style>",
        uslb_css(),
        "</style>",
        f"<h2 class='pocus-head'>{esc(dataset['name'])}</h2>",
        "<p class='pocus-sub'>POC - Ultrasound Logbook</p>",
        "<section class='pocus-sec'>",
        "<h3>Question 1. Regarding the review period</h3>",
        "<table class='pocus-table'>",
        "<thead>",
        "<tr><th class='col-question'>Question</th><th class='col-response' style='text-align:left;'>Response</th></tr>",
        "</thead>",
        "<tbody>",
    ]
    total_scans_label = clean_text(total_scans.get("formName") or total_scans["name"])
    lines.extend([
        "<tr class='pocus-group-header'><td colspan='2'>"
        f"{render_q('1a.', total_scans_label)}"
        "</td></tr>",
    ])
    for location_label, coc_name in [("Antenatal clinic", "antenatal clinic"), ("Maternity ward", "maternity ward")]:
        coc_id = scan_cocs[coc_name]
        field_id = f"{total_scans['id']}-{coc_id}-val"
        fields.append(field_id)
        lines.append(
            f"<tr class='pocus-sub-item'><td>{esc(location_label)}</td>"
            f"<td class='col-response'>{input_cell(field_id, f'{total_scans_label} - {location_label}')}</td></tr>"
        )
    lines.extend(["</tbody>", "</table>", "</section>"])

    lines.extend([
        "<section class='pocus-sec'>",
        "<h3>Question 1. Review-period summary continued</h3>",
        "<table class='pocus-table'>",
        "<thead>",
        "<tr><th class='col-question'>Question</th><th class='col-response' style='text-align:left;'>Response</th></tr>",
        "</thead>",
        "<tbody>",
    ])
    referrals_any_id = f"{referrals_any['id']}-HllvX50cXC0-val"
    fields.append(referrals_any_id)
    ref_any_label = clean_text(referrals_any.get("formName") or referrals_any["name"])
    lines.append(f"<tr><td>{render_q('1b.', ref_any_label)}</td><td class='col-response'>{input_cell(referrals_any_id, ref_any_label)}</td></tr>")
    lines.extend(["</tbody>", "</table>"])

    lines.extend([
        "<div class='summary-stack'>",
        "<table class='summary-table'>",
        "<thead><tr><th class='summary-row-label'>Referrals</th><th>Antenatal</th><th>Maternity Ward</th></tr></thead>",
        "<tbody>",
    ])
    for label, anc_de, mw_de in referral_order:
        anc_field_id = f"{anc_de['id']}-HllvX50cXC0-val"
        mw_field_id = f"{mw_de['id']}-HllvX50cXC0-val"
        fields.extend([anc_field_id, mw_field_id])
        lines.append(
            "<tr>"
            f"<td>{esc(label)}</td>"
            f"<td>{input_cell(anc_field_id, f'{label} - Antenatal', klass='summary-input')}</td>"
            f"<td>{input_cell(mw_field_id, f'{label} - Maternity ward', klass='summary-input')}</td>"
            "</tr>"
        )
    lines.extend(["</tbody>", "</table>"])

    lines.extend([
        "<table class='summary-table'>",
        "<thead><tr><th class='summary-row-label'>Cesarean Sections</th><th>Planned</th><th>Emergent</th></tr></thead>",
        "<tbody>",
    ])
    for label, combined_de, cocs in cesarean_order:
        row = [f"<tr><td>{esc(label)}</td>"]
        for heading in ["Planned", "Emergent"]:
            coc_id = pick_coc_id(cocs, heading, "cesare")
            field_id = f"{combined_de['id']}-{coc_id}-val"
            fields.append(field_id)
            row.append(f"<td>{input_cell(field_id, f'{label} - {heading}', klass='summary-input')}</td>")
        row.append("</tr>")
        lines.append("".join(row))
    lines.extend(["</tbody>", "</table>", "</div>", "</section>"])

    lines.extend([
        "<section class='pocus-sec'>",
        "<h3>Question 2. Complications detected with ultrasound over this time period</h3>",
        "<div class='matrix-shell'>",
        "<div class='matrix-table-wrap'>",
        "<table class='matrix-table'>",
        "<thead>",
        "<tr>",
        "<th rowspan='2' class='sticky-col'>Resulting action</th>",
    ])
    for complication, keys in grouped_complications:
        words = complication.split()
        midpoint = (len(words) + 1) // 2
        label = f"{esc(' '.join(words[:midpoint]))}<br>{esc(' '.join(words[midpoint:]))}" if len(words) > 1 else esc(complication)
        lines.append(f"<th colspan='2' class='th-group'>{label}</th>")
    lines.extend([
        "</tr>",
        "<tr class='anc-mw-lbl'>",
    ])
    for _complication, _keys in grouped_complications:
        lines.extend(["<th>ANC</th>", "<th>MW</th>"])
    lines.extend([
        "</tr>",
        "</thead>",
        "<tbody>",
    ])
    for row_label, de in matrix_row_defs:
        row = [f"<tr><td class='sticky-col'>{esc(row_label)}</td>"]
        for _complication, keys in grouped_complications:
            for loc_label, loc_key in [("Antenatal clinic", "antenatal clinic"), ("Maternity ward", "maternity ward")]:
                coc_id = matrix_cocs[keys[loc_key]]
                field_id = f"{de['id']}-{coc_id}-val"
                fields.append(field_id)
                row.append(f"<td>{input_cell(field_id, f'{row_label} - {loc_label}, {_complication}', klass='matrix-input')}</td>")
        row.append("</tr>")
        lines.append("".join(row))
    lines.extend([
        "</tbody>",
        "</table>",
        "</div>",
        "</div>",
        "</section>",
        "</div>",
    ])
    return "\n".join(lines), fields


def snapshot_payload(api: Api) -> dict[str, Any]:
    mwlb_ds = fetch_dataset(api, MWLB_DATASET_ID)
    uslb_ds = fetch_dataset(api, USLB_DATASET_ID)
    mwlb_form = fetch_form(api, MWLB_FORM_ID)
    uslb_form = fetch_form(api, USLB_FORM_ID)
    return {
        "capturedAtUtc": now_stamp(),
        "instanceUrl": api.base,
        "dataSets": [mwlb_ds, uslb_ds],
        "dataEntryForms": [mwlb_form, uslb_form],
    }


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def verify_dataset(api: Api, dataset_id: str, expected_fields: list[str]) -> dict[str, Any]:
    ds = fetch_dataset(api, dataset_id)
    form = fetch_form(api, (ds.get("dataEntryForm") or {}).get("id"))
    html_code = form.get("htmlCode", "")
    return {
        "dataSetId": dataset_id,
        "formId": form.get("id"),
        "orgUnitCount": len(ds.get("organisationUnits") or []),
        "publicAccess": ds.get("publicAccess"),
        "formPublicAccess": form.get("publicAccess"),
        "userAccessCount": len(form.get("userAccesses") or []),
        "userGroupAccessCount": len(form.get("userGroupAccesses") or []),
        "expectedFieldCount": len(expected_fields),
        "renderedFieldCount": len(re.findall(r'id=\"[A-Za-z][A-Za-z0-9]{10}(?:-[A-Za-z][A-Za-z0-9]{10})?-val\"', html_code)),
        "allExpectedFieldsPresent": all(field_id in html_code for field_id in expected_fields),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Rebuild aggregate custom forms with benchmark layout and current live metadata.")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--report", default="")
    args = parser.parse_args()

    base, username, password = load_config(args.config)
    api = Api(base, username, password)
    stamp = now_stamp()

    mwlb_ds = fetch_dataset(api, MWLB_DATASET_ID)
    uslb_ds = fetch_dataset(api, USLB_DATASET_ID)
    mwlb_form = fetch_form(api, MWLB_FORM_ID)
    uslb_form = fetch_form(api, USLB_FORM_ID)

    mwlb_html, mwlb_fields = build_mwlb_html(mwlb_ds)
    uslb_html, uslb_fields = build_uslb_html(uslb_ds)

    preview_path = ARTIFACT_DIR / f"aggregate_hybrid_form_preview_{stamp}.json"
    write_json(
        preview_path,
        {
            "capturedAtUtc": stamp,
            "mwlb": {"formId": MWLB_FORM_ID, "fieldCount": len(mwlb_fields), "htmlCode": mwlb_html},
            "uslb": {"formId": USLB_FORM_ID, "fieldCount": len(uslb_fields), "htmlCode": uslb_html},
        },
    )

    backup_path = None
    dry_status, dry_payload = api.post(
        "metadata?importStrategy=CREATE_AND_UPDATE&atomicMode=ALL&dryRun=true",
        {
            "dataEntryForms": [
                {
                    "id": MWLB_FORM_ID,
                    "name": mwlb_form["name"],
                    "htmlCode": mwlb_html,
                    "publicAccess": mwlb_form.get("publicAccess"),
                    "externalAccess": mwlb_form.get("externalAccess"),
                    "userGroupAccesses": mwlb_form.get("userGroupAccesses") or [],
                    "userAccesses": mwlb_form.get("userAccesses") or [],
                },
                {
                    "id": USLB_FORM_ID,
                    "name": uslb_form["name"],
                    "htmlCode": uslb_html,
                    "publicAccess": uslb_form.get("publicAccess"),
                    "externalAccess": uslb_form.get("externalAccess"),
                    "userGroupAccesses": uslb_form.get("userGroupAccesses") or [],
                    "userAccesses": uslb_form.get("userAccesses") or [],
                },
            ]
        },
    )

    apply_status = 0
    apply_payload: Any = {"status": "skipped"}
    if args.apply and dry_status == 200:
        backup_path = ARTIFACT_DIR / f"aggregate_hybrid_form_backup_pre_apply_{stamp}.json"
        write_json(backup_path, snapshot_payload(api))
        apply_status, apply_payload = api.post(
            "metadata?importStrategy=CREATE_AND_UPDATE&atomicMode=ALL&dryRun=false",
            {
                "dataEntryForms": [
                    {
                        "id": MWLB_FORM_ID,
                        "name": mwlb_form["name"],
                        "htmlCode": mwlb_html,
                        "publicAccess": mwlb_form.get("publicAccess"),
                        "externalAccess": mwlb_form.get("externalAccess"),
                        "userGroupAccesses": mwlb_form.get("userGroupAccesses") or [],
                        "userAccesses": mwlb_form.get("userAccesses") or [],
                    },
                    {
                        "id": USLB_FORM_ID,
                        "name": uslb_form["name"],
                        "htmlCode": uslb_html,
                        "publicAccess": uslb_form.get("publicAccess"),
                        "externalAccess": uslb_form.get("externalAccess"),
                        "userGroupAccesses": uslb_form.get("userGroupAccesses") or [],
                        "userAccesses": uslb_form.get("userAccesses") or [],
                    },
                ]
            },
        )

    verification = {
        "mwlb": verify_dataset(api, MWLB_DATASET_ID, mwlb_fields) if args.apply and apply_status == 200 else {},
        "uslb": verify_dataset(api, USLB_DATASET_ID, uslb_fields) if args.apply and apply_status == 200 else {},
    }

    report_path = Path(args.report) if args.report else ARTIFACT_DIR / f"aggregate_hybrid_form_rebuild_accountability_{stamp}.json"
    write_json(
        report_path,
        {
            "timestampUtc": stamp,
            "instanceUrl": api.base,
            "protectedSurfacesTouched": ["dataEntryForms.htmlCode", "dataEntryForms CSS", "layout structure", "question ordering"],
            "userApprovalObtained": True,
            "previewArtifact": str(preview_path),
            "backupArtifact": str(backup_path) if backup_path else None,
            "dryRun": {"http": dry_status, "payload": dry_payload},
            "apply": {"http": apply_status, "payload": apply_payload},
            "verification": verification,
        },
    )

    print(json.dumps({"preview": str(preview_path), "backup": str(backup_path) if backup_path else None, "report": str(report_path)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
