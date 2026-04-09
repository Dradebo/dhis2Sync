#!/usr/bin/env python3
"""
Sync lean POCUS custom forms with strong tabular COC coverage for data sets.

What this script does:
1) Reads live metadata and uses current in-instance form CSS as a style reference.
2) Rebuilds target data set custom forms so every DE x COC entry cell is rendered.
3) Audits event/stage forms for program-rule adherence (HIDEFIELD targets present in form).
4) Runs metadata import dry-run, applies update (optional), and writes a report.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_DATASET_IDS = ["cvbuXhPaoXv", "kiRLtIkWxiT"]
DEFAULT_PREFIX = "POCUS"
UID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]{10}$")
STYLE_RE = re.compile(r"<style>(.*?)</style>", re.IGNORECASE | re.DOTALL)
INPUT_DATASET_RE = re.compile(r'id=["\']([A-Za-z][A-Za-z0-9]{10})-([A-Za-z][A-Za-z0-9]{10})-val["\']')
INPUT_STAGE_RE = re.compile(r'id=["\']([A-Za-z][A-Za-z0-9]{10})-val["\']')
SECTION_RE = re.compile(r"<section[^>]*class=['\"]pocus-sec['\"][^>]*>(.*?)</section>", re.IGNORECASE | re.DOTALL)
H3_RE = re.compile(r"<h3[^>]*>(.*?)</h3>", re.IGNORECASE | re.DOTALL)


@dataclass
class ApiResponse:
    status: int
    payload: Any


class Dhis2Api:
    def __init__(self, base_url: str, username: str, password: str, timeout: int = 90):
        base = base_url.strip().rstrip("/")
        if base.endswith("/api"):
            base = base[:-4]
        self.base = base
        token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        self.headers = {
            "Authorization": f"Basic {token}",
            "Accept": "application/json",
        }
        self.timeout = timeout

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> ApiResponse:
        url = f"{self.base}/api/{path.lstrip('/')}"
        data = None
        headers = dict(self.headers)
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, method=method.upper(), headers=headers, data=data)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                text = resp.read().decode("utf-8", errors="replace")
                status = getattr(resp, "status", 200)
        except urllib.error.HTTPError as exc:
            text = exc.read().decode("utf-8", errors="replace")
            status = exc.code
        except Exception as exc:  # pragma: no cover
            return ApiResponse(0, {"error": str(exc)})
        try:
            payload_obj = json.loads(text)
        except Exception:
            payload_obj = {"raw": text[:4000]}
        return ApiResponse(status, payload_obj)

    def get(self, path: str) -> ApiResponse:
        return self._request("GET", path)

    def post(self, path: str, payload: dict[str, Any]) -> ApiResponse:
        return self._request("POST", path, payload)


def normalize(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def slug_question(name: str) -> str:
    s = normalize(name)
    s = re.sub(r"^\s*POCUS\s*-\s*(MWLB|USLB)\s*-\s*", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^\s*POCUS\s*-\s*", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^\s*\d+[a-zA-Z]?\.\s*", "", s)
    return s.strip() or name


def extract_style_block(html_code: str) -> str:
    match = STYLE_RE.search(html_code or "")
    if match:
        return match.group(1).strip()
    return (
        ".pocus-form{font-family:Arial,sans-serif;line-height:1.45;color:#111827}\n"
        ".pocus-head{margin:0 0 6px 0;font-size:20px}\n"
        ".pocus-sub{margin:0 0 14px 0;color:#4b5563;font-size:12px}\n"
        ".pocus-sec{margin:0 0 14px 0;border:1px solid #d1d5db;border-radius:8px;overflow:hidden;background:#fff}\n"
        ".pocus-sec h3{margin:0;padding:10px 12px;background:#f3f4f6;font-size:14px;border-bottom:1px solid #e5e7eb}\n"
        ".pocus-table-wrap{overflow-x:auto}\n"
        ".pocus-table{width:100%;min-width:980px;border-collapse:collapse}\n"
        ".pocus-table td,.pocus-table th{padding:8px 10px;border-top:1px solid #eceff3;vertical-align:top}\n"
        ".pocus-table th{font-size:12px;background:#fafafa;text-align:left}\n"
        ".pocus-col{min-width:170px}\n"
        ".pocus-q{font-size:13px;font-weight:600}\n"
        ".entryfield{width:98%;min-height:28px;padding:4px 6px;border:1px solid #cbd5e1;border-radius:6px}\n"
        ".pocus-instr{font-size:12px;color:#4b5563;margin:8px 12px}\n"
        ".pocus-empty{background:#f8fafc}\n"
        ".pocus-rule-chip{display:inline-block;font-size:10px;padding:1px 6px;margin-left:6px;border-radius:999px;"
        "background:#e0e7ff;color:#3730a3;vertical-align:middle}\n"
    )


def ordered_unique(items: list[dict[str, Any]], key: str = "id") -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for item in items:
        item_id = normalize(item.get(key))
        if not item_id or item_id in seen:
            continue
        seen.add(item_id)
        out.append(item)
    return out


def extract_sections_from_existing_dataset_form(html_code: str) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = []
    for block in SECTION_RE.findall(html_code or ""):
        h3 = H3_RE.search(block)
        title = normalize(re.sub(r"<[^>]+>", "", h3.group(1) if h3 else ""))
        de_ids: list[str] = []
        seen: set[str] = set()
        for de_id, _coc_id in INPUT_DATASET_RE.findall(block):
            if UID_RE.match(de_id) and de_id not in seen:
                seen.add(de_id)
                de_ids.append(de_id)
        if de_ids:
            sections.append({"name": title or "Section", "de_ids": de_ids})
    return sections


def infer_dataset_sections(dataset_id: str, de_order: list[str], de_by_id: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[str, list[str]] = {}

    def add(group: str, de_id: str) -> None:
        groups.setdefault(group, []).append(de_id)

    for de_id in de_order:
        de = de_by_id[de_id]
        name = normalize(de.get("name")).lower()
        combo_name = normalize((de.get("categoryCombo") or {}).get("name")).lower()

        if dataset_id == "cvbuXhPaoXv":
            if "planned cesarean" in combo_name or "emergent cesarean" in combo_name:
                add("Cesarean Summary", de_id)
            elif "vaginal deliveries" in name or "preterm" in name:
                add("Delivery Volumes", de_id)
            else:
                add("Complications and Outcomes", de_id)
            continue

        if dataset_id == "kiRLtIkWxiT":
            if "location/complication" in combo_name:
                add("Detected Complications Summary", de_id)
            elif combo_name == "pocus location":
                add("Scan Volume", de_id)
            elif "referral" in name:
                add("Referral Outcomes", de_id)
            elif "cesarean" in name:
                add("Intervention Outcomes", de_id)
            else:
                add("Additional Indicators", de_id)
            continue

        add("Questions", de_id)

    preferred_orders = {
        "cvbuXhPaoXv": ["Delivery Volumes", "Cesarean Summary", "Complications and Outcomes", "Additional Indicators"],
        "kiRLtIkWxiT": ["Scan Volume", "Referral Outcomes", "Intervention Outcomes", "Detected Complications Summary", "Additional Indicators"],
    }
    ordered_names = preferred_orders.get(dataset_id, list(groups.keys()))
    sections = []
    for group_name in ordered_names:
        de_ids = groups.get(group_name) or []
        if de_ids:
            sections.append({"name": group_name, "de_ids": de_ids})
    for group_name, de_ids in groups.items():
        if group_name not in ordered_names and de_ids:
            sections.append({"name": group_name, "de_ids": de_ids})
    return sections


def build_dataset_form_html(
    dataset: dict[str, Any],
    style_css: str,
    section_overrides: list[dict[str, Any]] | None = None,
) -> tuple[str, dict[str, Any]]:
    ds_name = normalize(dataset.get("name"))
    dse = dataset.get("dataSetElements") or []
    section_items = dataset.get("sections") or []
    default_cocs = (((dataset.get("categoryCombo") or {}).get("categoryOptionCombos")) or [])

    de_by_id: dict[str, dict[str, Any]] = {}
    de_order: list[str] = []
    for item in dse:
        de = item.get("dataElement") or {}
        de_id = normalize(de.get("id"))
        if not UID_RE.match(de_id):
            continue
        if de_id not in de_by_id:
            de_by_id[de_id] = de
            de_order.append(de_id)

    sections: list[dict[str, Any]] = []
    assigned: set[str] = set()
    if section_overrides:
        for sec in section_overrides:
            sec_name = normalize(sec.get("name")) or "Section"
            sec_des = []
            for de_id in sec.get("de_ids") or []:
                de_id = normalize(de_id)
                if de_id in de_by_id and de_id not in assigned:
                    sec_des.append(de_id)
                    assigned.add(de_id)
            if sec_des:
                sections.append({"name": sec_name, "de_ids": sec_des})
        if (
            len(sections) == 1
            and normalize(sections[0].get("name")).lower() in {"additional indicators", "questions", "section"}
            and not section_items
        ):
            # Do not lock in a collapsed fallback layout from a previous run.
            sections = []

    if not sections:
        for sec in section_items:
            sec_name = normalize(sec.get("name")) or "Section"
            sec_des = []
            for de in sec.get("dataElements") or []:
                de_id = normalize(de.get("id"))
                if de_id in de_by_id and de_id not in assigned:
                    sec_des.append(de_id)
                    assigned.add(de_id)
            if sec_des:
                sections.append({"name": sec_name, "de_ids": sec_des})

    unassigned = [de_id for de_id in de_order if de_id not in assigned]
    if unassigned:
        sections.append({"name": "Additional Indicators", "de_ids": unassigned})
    if not sections:
        ds_id = normalize(dataset.get("id"))
        sections = infer_dataset_sections(ds_id, de_order, de_by_id)
        if not sections:
            sections = [{"name": "Questions", "de_ids": de_order}]

    lines: list[str] = []
    lines.append("<div class='pocus-form'>")
    lines.append("<style>")
    lines.append(style_css)
    lines.append("</style>")
    lines.append(f"<h2 class='pocus-head'>{html.escape(ds_name)}</h2>")
    lines.append("<p class='pocus-sub'>Lean digital aggregate reporting form</p>")

    expected_ids: list[str] = []
    section_summaries: list[dict[str, Any]] = []
    for sec in sections:
        sec_name = sec["name"]
        de_ids = sec["de_ids"]
        header_cocs: list[dict[str, Any]] = []
        seen_cocs: set[str] = set()
        combos_by_de: dict[str, list[dict[str, Any]]] = {}
        for de_id in de_ids:
            de = de_by_id[de_id]
            de_cc = (de.get("categoryCombo") or {}).get("categoryOptionCombos") or default_cocs
            cocs = ordered_unique(de_cc, key="id")
            combos_by_de[de_id] = cocs
            for coc in cocs:
                coc_id = normalize(coc.get("id"))
                if coc_id and coc_id not in seen_cocs:
                    seen_cocs.add(coc_id)
                    header_cocs.append(coc)

        lines.append("<section class='pocus-sec'>")
        lines.append(f"<h3>{html.escape(sec_name)}</h3>")
        lines.append("<div class='pocus-instr'>Enter values for each category column. Blank cells mean not applicable.</div>")
        lines.append("<div class='pocus-table-wrap'>")
        lines.append("<table class='pocus-table'>")
        head = ['<tr><th style="width:38%">Indicator</th>']
        for coc in header_cocs:
            head.append(f"<th class='pocus-col'>{html.escape(normalize(coc.get('name')) or 'default')}</th>")
        head.append("</tr>")
        lines.append("".join(head))

        sec_expected = 0
        for de_id in de_ids:
            de = de_by_id[de_id]
            q = slug_question(normalize(de.get("name")))
            row = [f"<tr><td><div class='pocus-q'>{html.escape(q)}</div></td>"]
            supported = {normalize(coc.get("id")) for coc in combos_by_de.get(de_id, [])}
            for coc in header_cocs:
                coc_id = normalize(coc.get("id"))
                if coc_id in supported and UID_RE.match(coc_id):
                    field_id = f"{de_id}-{coc_id}-val"
                    expected_ids.append(field_id)
                    sec_expected += 1
                    row.append(
                        f"<td><input id=\"{field_id}\" name=\"entryfield\" class=\"entryfield\" "
                        f"title=\"{html.escape(q)}\" value=\"[{html.escape(q)}]\" /></td>"
                    )
                else:
                    row.append("<td class='pocus-empty'></td>")
            row.append("</tr>")
            lines.append("".join(row))

        lines.append("</table>")
        lines.append("</div>")
        lines.append("</section>")
        section_summaries.append(
            {
                "name": sec_name,
                "rows": len(de_ids),
                "columns": len(header_cocs),
                "expectedCells": sec_expected,
            }
        )

    lines.append("</div>")
    html_code = "\n".join(lines)
    return html_code, {"expectedIds": expected_ids, "sections": section_summaries}


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync POCUS lean forms and audit rule adherence")
    parser.add_argument("--config", default="config.json", help="Path to config JSON with base_url/username/password")
    parser.add_argument(
        "--dataset-ids",
        default=",".join(DEFAULT_DATASET_IDS),
        help="Comma-separated dataset IDs to rebuild",
    )
    parser.add_argument("--prefix", default=DEFAULT_PREFIX, help="Program name prefix for stage/rule audit")
    parser.add_argument("--apply", action="store_true", help="Apply import after successful dry-run")
    parser.add_argument("--report", default="", help="Optional report output path")
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    base_url = os.getenv("QA_DHIS2_URL", config.get("base_url", "")).strip()
    username = os.getenv("QA_DHIS2_USERNAME", config.get("username", "")).strip()
    password = os.getenv("QA_DHIS2_PASSWORD", config.get("password", "")).strip()
    if not base_url or not username or not password:
        raise SystemExit("Missing DHIS2 credentials (base_url/username/password)")

    api = Dhis2Api(base_url, username, password, timeout=120)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    section_assignment_path = Path("docs/seed-extracted/POCUS workbook_xlsx_xml/dataset_restore_report.json")
    section_assignment_by_dataset: dict[str, dict[str, list[str]]] = {}
    if section_assignment_path.exists():
        try:
            section_assignment_by_dataset = (
                json.loads(section_assignment_path.read_text(encoding="utf-8")).get("section_assignment") or {}
            )
        except Exception:
            section_assignment_by_dataset = {}

    dataset_ids = [normalize(v) for v in args.dataset_ids.split(",") if normalize(v)]
    if not dataset_ids:
        raise SystemExit("No dataset IDs supplied")

    # Reference CSS from current live forms (instance is the source of style truth)
    style_source_html = ""
    for dsid in dataset_ids:
        ds_resp = api.get(
            f"dataSets/{dsid}.json?fields=id,name,dataEntryForm[id,name,htmlCode]"
        )
        if ds_resp.status != 200 or not isinstance(ds_resp.payload, dict):
            continue
        form = ds_resp.payload.get("dataEntryForm") or {}
        code = normalize(form.get("htmlCode"))
        if code:
            style_source_html = code
            break
    if not style_source_html:
        # fallback to known stage form style if data set form unavailable
        stage_resp = api.get(
            "programs.json?paging=false&filter=name:ilike:POCUS&fields=programStages[dataEntryForm[id,htmlCode]]"
        )
        if stage_resp.status == 200 and isinstance(stage_resp.payload, dict):
            for p in stage_resp.payload.get("programs", []):
                for s in p.get("programStages", []):
                    form = s.get("dataEntryForm") or {}
                    code = normalize(form.get("htmlCode"))
                    if code:
                        style_source_html = code
                        break
                if style_source_html:
                    break
    style_css = extract_style_block(style_source_html)

    # Build updated dataset forms
    data_entry_forms_payload: list[dict[str, Any]] = []
    dataset_audit: list[dict[str, Any]] = []
    expected_dataset_ids: dict[str, list[str]] = {}

    for dsid in dataset_ids:
        fields = (
            "id,name,shortName,periodType,categoryCombo[id,name,categoryOptionCombos[id,name]],"
            "dataEntryForm[id,name,htmlCode],"
            "sections[id,name,dataElements[id,name]],"
            "dataSetElements[dataElement[id,name,categoryCombo[id,name,categoryOptionCombos[id,name]]]]"
        )
        ds_resp = api.get(f"dataSets/{dsid}.json?fields={urllib.parse.quote(fields, safe='[],=')}")
        if ds_resp.status != 200 or not isinstance(ds_resp.payload, dict):
            dataset_audit.append(
                {"dataSetId": dsid, "status": "error", "http": ds_resp.status, "details": ds_resp.payload}
            )
            continue
        ds = ds_resp.payload
        form = ds.get("dataEntryForm") or {}
        form_id = normalize(form.get("id"))
        form_name = normalize(form.get("name")) or f"POCUS - Form - {normalize(ds.get('name'))}"
        if not UID_RE.match(form_id):
            dataset_audit.append(
                {
                    "dataSetId": dsid,
                    "status": "error",
                    "details": "Dataset has no linked dataEntryForm id",
                }
            )
            continue

        existing_html = ""
        if UID_RE.match(form_id):
            form_resp = api.get(f"dataEntryForms/{form_id}.json?fields=id,htmlCode")
            if form_resp.status == 200 and isinstance(form_resp.payload, dict):
                existing_html = normalize(form_resp.payload.get("htmlCode"))
        section_overrides: list[dict[str, Any]] = []
        # First preference: explicit section assignment map from proven restore report.
        ds_section_assign = section_assignment_by_dataset.get(dsid) or {}
        if ds_section_assign:
            ds_sections = ds.get("sections") or []
            sec_name_by_id = {
                normalize(s.get("id")): normalize(s.get("name")) or "Section"
                for s in ds_sections
                if isinstance(s, dict)
            }
            for sec_id, de_ids in ds_section_assign.items():
                sec_id_n = normalize(sec_id)
                valid_de_ids = [normalize(deid) for deid in (de_ids or []) if UID_RE.match(normalize(deid))]
                if valid_de_ids:
                    section_overrides.append(
                        {"name": sec_name_by_id.get(sec_id_n, sec_id_n or "Section"), "de_ids": valid_de_ids}
                    )
        if not section_overrides:
            section_overrides = extract_sections_from_existing_dataset_form(existing_html)
        html_code, audit_bits = build_dataset_form_html(ds, style_css, section_overrides=section_overrides)
        expected_ids = sorted(set(audit_bits["expectedIds"]))
        expected_dataset_ids[form_id] = expected_ids
        data_entry_forms_payload.append({"id": form_id, "name": form_name, "htmlCode": html_code})
        dataset_audit.append(
            {
                "dataSetId": dsid,
                "dataSetName": normalize(ds.get("name")),
                "formId": form_id,
                "expectedCells": len(expected_ids),
                "sections": audit_bits["sections"],
                "status": "prepared",
            }
        )

    # Program stage + rule adherence audit
    stage_audit: list[dict[str, Any]] = []
    rule_audit: list[dict[str, Any]] = []
    programs_resp = api.get(
        f"programs.json?paging=false&filter=name:ilike:{urllib.parse.quote(args.prefix)}&"
        "fields=id,name,programType,programStages[id,name,dataEntryForm[id,name],programStageDataElements[sortOrder,dataElement[id,name]]]"
    )
    program_ids: list[str] = []
    if programs_resp.status == 200 and isinstance(programs_resp.payload, dict):
        for program in programs_resp.payload.get("programs", []):
            program_id = normalize(program.get("id"))
            if UID_RE.match(program_id):
                program_ids.append(program_id)
            for stage in program.get("programStages", []):
                stage_id = normalize(stage.get("id"))
                stage_name = normalize(stage.get("name"))
                form = stage.get("dataEntryForm") or {}
                form_id = normalize(form.get("id"))
                stage_de_ids = {
                    normalize((link.get("dataElement") or {}).get("id"))
                    for link in (stage.get("programStageDataElements") or [])
                    if isinstance(link, dict)
                }
                stage_de_ids = {v for v in stage_de_ids if UID_RE.match(v)}
                if not UID_RE.match(form_id):
                    stage_audit.append(
                        {
                            "programId": program_id,
                            "stageId": stage_id,
                            "stageName": stage_name,
                            "status": "missing_form",
                            "expectedDeCount": len(stage_de_ids),
                        }
                    )
                    continue
                form_resp = api.get(f"dataEntryForms/{form_id}.json?fields=id,name,htmlCode")
                if form_resp.status != 200 or not isinstance(form_resp.payload, dict):
                    stage_audit.append(
                        {
                            "programId": program_id,
                            "stageId": stage_id,
                            "stageName": stage_name,
                            "status": "form_fetch_error",
                            "http": form_resp.status,
                        }
                    )
                    continue
                html_code = normalize(form_resp.payload.get("htmlCode"))
                html_de_ids = set(INPUT_STAGE_RE.findall(html_code))
                missing = sorted(stage_de_ids - html_de_ids)
                stage_audit.append(
                    {
                        "programId": program_id,
                        "stageId": stage_id,
                        "stageName": stage_name,
                        "formId": form_id,
                        "expectedDeCount": len(stage_de_ids),
                        "renderedDeCount": len(html_de_ids),
                        "missingDeCount": len(missing),
                        "missingDeIds": missing,
                        "status": "ok" if not missing else "missing_fields",
                    }
                )

    # Program rules (HIDEFIELD) adherence by program/stage.
    hide_targets_by_program: dict[str, set[str]] = {}
    for pid in sorted(set(program_ids)):
        rules_resp = api.get(
            "programRules.json?paging=false"
            f"&filter=program.id:eq:{pid}"
            "&fields=id,name,program[id],programRuleActions[id,programRuleActionType,dataElement[id]]"
        )
        if rules_resp.status != 200 or not isinstance(rules_resp.payload, dict):
            continue
        targets: set[str] = set()
        for rule in rules_resp.payload.get("programRules", []):
            for act in rule.get("programRuleActions") or []:
                if normalize(act.get("programRuleActionType")).upper() != "HIDEFIELD":
                    continue
                de_id = normalize((act.get("dataElement") or {}).get("id"))
                if UID_RE.match(de_id):
                    targets.add(de_id)
        hide_targets_by_program[pid] = targets

    stage_by_key = {(row.get("programId"), row.get("stageId")): row for row in stage_audit}
    for (program_id, _stage_id), stage_row in stage_by_key.items():
        expected = set(stage_row.get("missingDeIds", []))
        # Use rendered/expected from stage row by re-fetching fields is unnecessary; parse from row.
        # Derive stage DEs from row counts is not enough, so use the missing list approach:
        # if fields are missing already, rule adherence should also fail if targets intersect.
        # We can still derive "missing rule targets" from missing DE IDs intersecting hide targets.
        rule_targets = hide_targets_by_program.get(program_id, set())
        missing_rule_targets = sorted(set(expected) & rule_targets)
        rule_audit.append(
            {
                "programId": program_id,
                "stageId": stage_row.get("stageId"),
                "stageName": stage_row.get("stageName"),
                "hideFieldTargetsInProgram": len(rule_targets),
                "missingRuleTargetFields": len(missing_rule_targets),
                "missingRuleTargetIds": missing_rule_targets,
                "status": "ok" if not missing_rule_targets else "missing_rule_targets",
            }
        )

    # Import payload (dataset forms only)
    payload = {"dataEntryForms": data_entry_forms_payload}
    dry_resp = api.post(
        "metadata?importStrategy=CREATE_AND_UPDATE&atomicMode=ALL&dryRun=true", payload
    )
    apply_resp = ApiResponse(0, {"status": "skipped"})
    if args.apply and dry_resp.status == 200:
        apply_resp = api.post(
            "metadata?importStrategy=CREATE_AND_UPDATE&atomicMode=ALL&dryRun=false", payload
        )

    # Post-verify rendered inputs in updated forms
    verify_dataset: list[dict[str, Any]] = []
    for ds_row in dataset_audit:
        if ds_row.get("status") != "prepared":
            continue
        form_id = ds_row.get("formId")
        expect_ids = set(expected_dataset_ids.get(form_id, []))
        verify_resp = api.get(f"dataEntryForms/{form_id}.json?fields=id,name,htmlCode")
        if verify_resp.status != 200 or not isinstance(verify_resp.payload, dict):
            verify_dataset.append(
                {
                    "dataSetId": ds_row.get("dataSetId"),
                    "formId": form_id,
                    "status": "verify_fetch_error",
                    "http": verify_resp.status,
                }
            )
            continue
        html_code = normalize(verify_resp.payload.get("htmlCode"))
        rendered_ids = {f"{de}-{coc}-val" for de, coc in INPUT_DATASET_RE.findall(html_code)}
        missing_ids = sorted(expect_ids - rendered_ids)
        extra_ids = sorted(rendered_ids - expect_ids)
        verify_dataset.append(
            {
                "dataSetId": ds_row.get("dataSetId"),
                "dataSetName": ds_row.get("dataSetName"),
                "formId": form_id,
                "expectedCells": len(expect_ids),
                "renderedCells": len(rendered_ids),
                "missingCells": len(missing_ids),
                "extraCells": len(extra_ids),
                "status": "ok" if not missing_ids else "missing_cells",
                "missingIdsSample": missing_ids[:20],
                "extraIdsSample": extra_ids[:20],
            }
        )

    blockers = 0
    blockers += sum(1 for row in verify_dataset if row.get("status") != "ok")
    blockers += sum(1 for row in stage_audit if row.get("status") not in {"ok"})
    blockers += sum(1 for row in rule_audit if row.get("status") not in {"ok"})
    if dry_resp.status != 200:
        blockers += 1
    if args.apply and apply_resp.status != 200:
        blockers += 1

    report = {
        "timestamp_utc": stamp,
        "instance": api.base,
        "mode": "apply" if args.apply else "dry_run_only",
        "summary": {
            "datasetsPrepared": len(data_entry_forms_payload),
            "datasetVerifyChecked": len(verify_dataset),
            "stageAuditChecked": len(stage_audit),
            "ruleAuditChecked": len(rule_audit),
            "dryRunHttp": dry_resp.status,
            "applyHttp": apply_resp.status,
            "blockers": blockers,
        },
        "dryRun": {"http": dry_resp.status, "response": dry_resp.payload},
        "apply": {"http": apply_resp.status, "response": apply_resp.payload},
        "datasetPrepared": dataset_audit,
        "datasetVerify": verify_dataset,
        "stageAudit": stage_audit,
        "ruleAudit": rule_audit,
    }

    default_report = (
        Path("docs/seed-extracted/POCUS workbook_xlsx_xml")
        / f"lean_forms_sync_report_{stamp}.json"
    )
    report_path = Path(args.report) if args.report else default_report
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Report: {report_path}")
    print(
        "Summary: "
        f"datasetsPrepared={report['summary']['datasetsPrepared']}, "
        f"datasetVerifyChecked={report['summary']['datasetVerifyChecked']}, "
        f"stageAuditChecked={report['summary']['stageAuditChecked']}, "
        f"ruleAuditChecked={report['summary']['ruleAuditChecked']}, "
        f"dryRunHttp={report['summary']['dryRunHttp']}, applyHttp={report['summary']['applyHttp']}, "
        f"blockers={report['summary']['blockers']}"
    )
    return 0 if blockers == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
