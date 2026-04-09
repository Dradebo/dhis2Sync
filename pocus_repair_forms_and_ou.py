#!/usr/bin/env python3
"""
Repair POCUS custom forms and dataset OU assignment.

What this script does:
1) Syncs POCUS data sets to facility-level organisation units derived from POCUS programs.
2) Rebuilds POCUS stage and data set custom forms from actual metadata links.
3) Uses evolved source layouts from docs as primary ordering/label guidance.
4) Verifies full field coverage after import.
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


UID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]{10}$")
STYLE_RE = re.compile(r"<style>(.*?)</style>", re.IGNORECASE | re.DOTALL)
SECTION_RE = re.compile(r"<section[^>]*>(.*?)</section>", re.IGNORECASE | re.DOTALL)
H3_RE = re.compile(r"<h3[^>]*>(.*?)</h3>", re.IGNORECASE | re.DOTALL)
ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.IGNORECASE | re.DOTALL)
CELL_RE = re.compile(r"<t[dh][^>]*>(.*?)</t[dh]>", re.IGNORECASE | re.DOTALL)
MARKER_RE = re.compile(r"\[([A-Za-z][A-Za-z0-9]{10})\]")
FORM_ID_IN_PREVIEW_RE = re.compile(r"Form:\s+.*?\(([A-Za-z][A-Za-z0-9]{10})\)", re.IGNORECASE)
INPUT_DATASET_RE = re.compile(r'id=["\']([A-Za-z][A-Za-z0-9]{10})-([A-Za-z][A-Za-z0-9]{10})-val["\']')
INPUT_STAGE_RE = re.compile(r'id=["\']([A-Za-z][A-Za-z0-9]{10})-val["\']')
LEADING_NUM_RE = re.compile(r"^\s*\d+[a-zA-Z]?[\)\.\-:]\s*")
Q_NUM_IN_NAME_RE = re.compile(r"\bquestion\s*(\d+)\b", re.IGNORECASE)
DE_NUMBERING_RE = re.compile(r"^\s*(\d+)([a-zA-Z]?)\s*[\)\.\-:]?\s*(.*)$")
# Nested numbering markers like "ii)", "(i)", "a)" at the start of a label.
# Intentionally requires a closing marker (')' or '.') so we don't strip normal words.
DE_NESTED_TOKEN_RE = re.compile(r"^\s*(\(?[ivxIVX]{1,6}\)?|\(?[a-zA-Z]\)?)\s*[\)\.]\s*(.*)$")
COLON_GROUP_RE = re.compile(r"^\s*(?:POCUS\s*-\s*)?(Midwife|Patient)\s*:\s*([^:]{2,48})\s*:\s*(.+)$", re.IGNORECASE)

DEFAULT_DATASET_IDS = ["cvbuXhPaoXv", "kiRLtIkWxiT"]
# Historical dataset form IDs used in earlier workstreams. When datasets no longer have a linked
# `dataEntryForm`, we can recreate these IDs via metadata import and reattach them.
DEFAULT_DATASET_FORM_IDS: dict[str, str] = {
    "cvbuXhPaoXv": "imVxeoNYbsK",  # MWLB
    "kiRLtIkWxiT": "X8MJWt6fcjM",  # USLB
}
PREVIEW_DIR = Path("docs/seed-extracted/POCUS workbook_xlsx_xml/form_previews")
SOURCE_LAYOUT_PAYLOAD = Path("docs/seed-extracted/POCUS workbook_xlsx_xml/custom_forms_metadata_payload.json")
CURATED_LAYOUTS_PATH = Path("docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_curated_layouts.json")
PAPER_TOOL_DIR = Path("docs/seed-extracted/from-downloads")
MERGED_TEST_STAGE_ID = "PKSwRZ8G4B6"
MERGED_TEST_SELECTOR_OPTIONSET = "POCUS - Pre/Post Test"

PAPER_TOOL_FILE_BY_NAME: dict[str, str] = {
    "POCUS - Individual Patient Data Collection Form": "Individual Patient Data Collection Form.txt",
    "POCUS - Quantitative Midwife Survey": "POCUS-Quantitative Midwife Survey.txt",
    "POCUS - Quantitative Patient Survey": "POCUS-Quantitative Patient Survey.txt",
    "POCUS - Qualitative Midwife Survey": "POCUS-Qualitative Midwife Survey.txt",
    "POCUS - Qualitative Patient Survey": "POCUS-Qualitative Patient Survey.txt",
    "POCUS - OSCE Evaluation": "OSCE evaluation form SL.txt",
    "POCUS - Course Assessment": "Course Assessment.txt",
    "POCUS - Pretest": "Pretest with answers.txt",
    "POCUS - Post-test": "Pretest with answers.txt",
    "POCUS - Maternity Ward Logbook": "Maternity Ward Logbook Data Collection Form.txt",
    "POCUS - Ultrasound Logbook": "Ultrasound Logbook Data Collection Form.txt",
}

MATCH_STOP_WORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "that",
    "this",
    "were",
    "was",
    "are",
    "has",
    "had",
    "have",
    "during",
    "prior",
    "after",
    "before",
    "over",
    "entire",
    "period",
    "count",
    "patient",
    "midwife",
    "pocus",
}

PAPER_IGNORE_PREFIXES = (
    "seed global health",
    "basic obstetric ultrasound",
    "basic obstetric pocus course assessment",
    "complete a separate form",
    "reviewer name",
    "date:",
    "answer the following",
    "for each question, circle the number that best describes your experience",
    "mode of delivery (circle one)",
)

ROMAN_NUMERALS = {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"}

POCUS_CSS_EXTRAS = (
    "\n"
    ".pocus-q{display:flex;gap:8px;align-items:baseline}\n"
    ".pocus-subq{display:flex;gap:8px;align-items:baseline}\n"
    ".pocus-qprefix{display:inline-block;min-width:54px;color:#6b7280;font-weight:700}\n"
    ".pocus-subprefix{display:inline-block;min-width:54px;color:#9ca3af;font-weight:700}\n"
    ".pocus-group-row td{background:#f8fafc;border-top:1px solid #e5e7eb}\n"
    ".pocus-group-title{display:flex;gap:8px;align-items:baseline;font-size:13px;font-weight:700}\n"
    ".pocus-subrow .pocus-qprefix{color:#9ca3af}\n"
    ".pocus-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 14px;padding:10px 12px}\n"
    ".pocus-grid-item{display:flex;gap:10px;align-items:flex-start;border:1px solid #e5e7eb;border-radius:10px;padding:10px;background:#fff}\n"
    ".pocus-grid-label{display:flex;gap:8px;align-items:baseline;font-size:12px;color:#111827}\n"
    ".pocus-grid-input{flex:0 0 auto;align-self:center}\n"
    ".pocus-form input[name='entryfield'],.pocus-form textarea[name='entryfield'],.pocus-form select[name='entryfield']{width:100%;max-width:100%;box-sizing:border-box;min-width:0}\n"
    ".pocus-hidden{display:none !important}\n"
)


@dataclass
class ApiResponse:
    status: int
    payload: Any


class Dhis2Api:
    def __init__(self, base_url: str, username: str, password: str, timeout: int = 120):
        base = base_url.strip().rstrip("/")
        if base.endswith("/api"):
            base = base[:-4]
        self.base = base
        token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        self.headers = {"Authorization": f"Basic {token}", "Accept": "application/json"}
        self.timeout = timeout

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> ApiResponse:
        if path.startswith("http://") or path.startswith("https://"):
            url = path
        else:
            url = f"{self.base}/api/{path.lstrip('/')}"
        headers = dict(self.headers)
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, method=method.upper(), headers=headers, data=data)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                status = getattr(resp, "status", 200)
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            status = exc.code
        except Exception as exc:  # pragma: no cover
            return ApiResponse(0, {"error": str(exc)})
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {"raw": raw[:4000]}
        return ApiResponse(status, parsed)

    def get(self, path: str) -> ApiResponse:
        return self._request("GET", path)

    def post(self, path: str, payload: dict[str, Any]) -> ApiResponse:
        return self._request("POST", path, payload)

    def delete(self, path: str) -> ApiResponse:
        return self._request("DELETE", path)


def fetch_single(api: Dhis2Api, endpoint: str, fields: str, *, uid: str) -> tuple[int, dict[str, Any] | None]:
    """
    Some DHIS2 deployments return incomplete nested collections from /{resource}/{id}.json with fields=...
    For high-nesting reads, fall back to the list endpoint filtered by id.
    """
    by_id = api.get(f"{endpoint}/{uid}.json?fields={urllib.parse.quote(fields, safe='[],=')}")
    if by_id.status == 200 and isinstance(by_id.payload, dict):
        return by_id.status, by_id.payload

    # Fallback: list endpoint
    by_list = api.get(
        f"{endpoint}.json?paging=false&filter=id:eq:{uid}&fields={urllib.parse.quote(fields, safe='[],=')}"
    )
    if by_list.status != 200 or not isinstance(by_list.payload, dict):
        return by_list.status, None
    key = endpoint
    if key.endswith("s"):
        key = key
    items = by_list.payload.get(key) or []
    if isinstance(items, list) and items:
        first = items[0]
        if isinstance(first, dict):
            return by_list.status, first
    return by_list.status, None


def fetch_dataset(api: Dhis2Api, ds_id: str, fields: str) -> tuple[int, dict[str, Any] | None]:
    status, ds = fetch_single(api, "dataSets", fields, uid=ds_id)
    if status != 200 or not isinstance(ds, dict):
        return status, None
    # Some instances return empty dataSetElements from the by-id endpoint; retry with list endpoint in that case.
    if not (ds.get("dataSetElements") or []):
        by_list = api.get(
            f"dataSets.json?paging=false&filter=id:eq:{ds_id}&fields={urllib.parse.quote(fields, safe='[],=')}"
        )
        if by_list.status == 200 and isinstance(by_list.payload, dict):
            items = by_list.payload.get("dataSets") or []
            if isinstance(items, list) and items and isinstance(items[0], dict) and (items[0].get("dataSetElements") or []):
                return 200, items[0]
    return status, ds


def normalize(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def html_to_text(value: str) -> str:
    text = re.sub(r"<[^>]+>", " ", value or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def clean_question_text(raw: str) -> str:
    text = normalize(raw)
    text = LEADING_NUM_RE.sub("", text)
    return text.strip()


def clean_de_name(name: str) -> str:
    text = normalize(name)
    text = re.sub(r"^\s*POCUS\s*-\s*", "", text, flags=re.IGNORECASE)
    return text.strip() or normalize(name)


def extract_style_block(html_code: str) -> str:
    match = STYLE_RE.search(html_code or "")
    if match:
        return match.group(1).strip() + POCUS_CSS_EXTRAS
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
        ".pocus-subq{font-size:12px;color:#4b5563;margin-top:2px}\n"
        ".entryfield{width:98%;min-height:28px;padding:4px 6px;border:1px solid #cbd5e1;border-radius:6px}\n"
        ".pocus-instr{font-size:12px;color:#4b5563;margin:8px 12px}\n"
        ".pocus-empty{background:#f8fafc}\n"
    ) + POCUS_CSS_EXTRAS


def alpha_index(idx: int) -> str:
    """0 -> a, 25 -> z, 26 -> aa, ..."""
    if idx < 0:
        return "a"
    out = ""
    n = idx
    while True:
        out = chr(ord("a") + (n % 26)) + out
        n = n // 26 - 1
        if n < 0:
            break
    return out


def strip_nested_prefix(text: str) -> str:
    rest = normalize(text)
    for _ in range(6):
        m = DE_NESTED_TOKEN_RE.match(rest)
        if not m:
            break
        token = normalize(m.group(1)).strip().strip("()").lower()
        tail = normalize(m.group(2))
        if token and (token in ROMAN_NUMERALS or len(token) == 1):
            rest = tail
            continue
        break
    return rest


def display_text_core(text: str) -> str:
    """Strip numbering/nested markers from the start of a label for display body text."""
    core = clean_question_text(text)
    core = strip_nested_prefix(core)
    return core.strip()


def ensure_question_index(q_key: str, question_num_by_key: dict[str, int], next_num: int) -> tuple[int, int]:
    q_key_n = normalize(q_key)
    q_index = question_num_by_key.get(q_key_n)
    if q_index is None:
        q_index = next_num
        question_num_by_key[q_key_n] = q_index
        next_num += 1
    return q_index, next_num


def alloc_subletter(q_key: str, detail: str, subletter_by_key: dict[str, dict[str, str]]) -> str:
    detail_n = normalize(detail)
    by_detail = subletter_by_key.setdefault(normalize(q_key), {})
    existing = by_detail.get(detail_n)
    if existing:
        return existing
    letter = alpha_index(len(by_detail))
    by_detail[detail_n] = letter
    return letter


def render_q_line(prefix: str, text: str, *, subrow: bool = False) -> str:
    cls = "pocus-q pocus-subrow" if subrow else "pocus-q"
    prefix_html = f"<span class='pocus-qprefix'>{html.escape(prefix)}</span>" if prefix else ""
    text_html = html.escape(text)
    return f"<div class='{cls}'>{prefix_html}<span>{text_html}</span></div>"


def render_sub_line(prefix: str, text: str) -> str:
    prefix_html = f"<span class='pocus-subprefix'>{html.escape(prefix)}</span>" if prefix else ""
    text_html = html.escape(text)
    return f"<div class='pocus-subq'>{prefix_html}<span>{text_html}</span></div>"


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


def qnum_from_name(name: str) -> int:
    m = Q_NUM_IN_NAME_RE.search(name or "")
    if m:
        return int(m.group(1))
    return 10**6


def infer_group_key_from_de_name(name: str) -> str:
    """
    Infer a stable grouping key from implicit numbering in data element names.

    Examples:
    - "2f. ii) a) ..." -> "2f"
    - "9d.i) ..." -> "9d"
    """
    text = canonical_label_from_de_name(normalize(name))
    text = text.replace(" ", " ").strip()
    m = DE_NUMBERING_RE.match(text)
    if not m:
        return ""
    num = normalize(m.group(1))
    letter = normalize(m.group(2)).lower()
    return f"{num}{letter}".strip()


def infer_colon_group_from_de_name(name: str) -> tuple[str, str, str]:
    """
    Infer event-program matrix/multi-select grouping from colon patterns.
    Example: "POCUS - Midwife: Confidence: Turning device on/off"
      -> ("confidence", "Confidence", "Turning device on/off")
    """
    text = normalize(name)
    m = COLON_GROUP_RE.match(text)
    if not m:
        return "", "", ""
    group = normalize(m.group(2))
    detail = normalize(m.group(3))
    if not group:
        return "", "", ""
    key = re.sub(r"[^a-z0-9]+", "_", group.lower()).strip("_")
    return key, group, detail


def stable_question_key(text: str) -> str:
    raw = normalize(text).lower()
    if not raw:
        return ""
    key = re.sub(r"[^a-z0-9]+", "_", raw).strip("_")
    return key[:64]


def numbering_blocks_grouping(base_prefix: str, nested_prefix: str) -> bool:
    """
    Returns True when DE numbering indicates the field is already a sub-question label
    (e.g. "2a.", "2f.", "2f. i)") and should not be re-lettered as part of an inferred group.

    Plain numeric prefixes like "1." are allowed to group when strong parent-detail structure exists.
    """
    bp = normalize(base_prefix).lower()
    if normalize(nested_prefix):
        return True
    return bool(re.match(r"^\d+[a-z]\.$", bp))


def extract_hierarchy_prefix_from_de_name(name: str) -> tuple[str, str]:
    """
    Return (base_prefix, nested_prefix) from DE names like:
      "POCUS - IPDCF - 2f. ii) a) ..." -> ("2f.", "ii) a)")
      "POCUS - USLB - 2a. ii) ..." -> ("2a.", "ii)")
    """
    label = canonical_label_from_de_name(normalize(name))
    m = DE_NUMBERING_RE.match(label)
    if not m:
        return "", ""
    base = (normalize(m.group(1)) + normalize(m.group(2)).lower()).strip()
    rest = normalize(m.group(3))
    nested: list[str] = []
    for _ in range(4):
        mm = DE_NESTED_TOKEN_RE.match(rest)
        if not mm:
            break
        token = normalize(mm.group(1)).strip().strip("()").lower()
        tail = normalize(mm.group(2))
        if token and (token in {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"} or len(token) == 1):
            nested.append(f"{token})")
            rest = tail
            continue
        break

    return (f"{base}." if base else ""), " ".join(nested).strip()


def infer_parent_and_sub_from_label(label: str) -> tuple[str, str]:
    """
    Best-effort split for nested display. Prefers stable parent text before " - ".
    """
    text = clean_question_text(label)
    if not text:
        return "", ""

    # Peel off nested tokens like "ii) a)" so they can become a sublabel.
    nested_tokens: list[str] = []
    rest = text
    for _ in range(4):
        m = DE_NESTED_TOKEN_RE.match(rest)
        if not m:
            break
        token = normalize(m.group(1))
        tail = normalize(m.group(2))
        token_clean = token.strip().strip("()").lower()
        if token_clean and (token_clean in {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"} or len(token_clean) == 1):
            nested_tokens.append(token_clean)
            rest = tail
            continue
        break

    if " - " in rest:
        left, right = rest.split(" - ", 1)
        left = normalize(left)
        right = normalize(right)
        if left and right:
            parent = left
            sub = right
            if nested_tokens:
                sub = f"{' '.join(nested_tokens)} {sub}".strip()
            return parent, sub

    if nested_tokens and rest:
        return rest, " ".join(nested_tokens).strip()
    return rest, ""


def parse_layout_from_html(html_code: str) -> dict[str, Any]:
    sections_out: list[dict[str, Any]] = []
    blocks = SECTION_RE.findall(html_code or "")
    if not blocks:
        blocks = [html_code or ""]
    for block in blocks:
        h3 = H3_RE.search(block)
        sec_name = clean_question_text(html_to_text(h3.group(1) if h3 else "")) or "Section"
        items: list[dict[str, str]] = []
        for row in ROW_RE.findall(block):
            cells = CELL_RE.findall(row)
            if not cells:
                continue
            left = clean_question_text(html_to_text(cells[0])) if len(cells) >= 1 else ""
            markers = MARKER_RE.findall(row)
            if not markers:
                continue
            for marker in markers:
                if not UID_RE.match(marker):
                    continue
                label = left or marker
                items.append({"de_id": marker, "label": label})
        if items:
            sections_out.append({"name": sec_name, "items": items})

    order: list[str] = []
    label_by_id: dict[str, str] = {}
    for sec in sections_out:
        for item in sec["items"]:
            de_id = item["de_id"]
            if de_id not in label_by_id:
                label_by_id[de_id] = item["label"]
            if de_id not in order:
                order.append(de_id)

    return {"sections": sections_out, "order": order, "labelById": label_by_id}


def merge_layout_labels(question_map: dict[str, str], layout: dict[str, Any]) -> None:
    for de_id, label in (layout.get("labelById") or {}).items():
        if UID_RE.match(de_id) and normalize(label):
            question_map[de_id] = normalize(label)


def normalize_layout(layout: dict[str, Any], *, curated: bool = False) -> dict[str, Any] | None:
    sections_out: list[dict[str, Any]] = []
    order: list[str] = []
    label_by_id: dict[str, str] = {}

    for sec in layout.get("sections") or []:
        sec_name = normalize(sec.get("name")) or "Section"
        items_out: list[dict[str, Any]] = []
        for item in sec.get("items") or []:
            de_id = normalize(item.get("de_id") or item.get("deId") or item.get("id"))
            if not UID_RE.match(de_id):
                continue
            row: dict[str, Any] = {"de_id": de_id}
            label = normalize(item.get("label"))
            question_label = normalize(
                item.get("questionLabel")
                or item.get("question_label")
                or item.get("parentLabel")
                or item.get("parent_label")
            )
            question_key = normalize(item.get("questionKey") or item.get("question_key"))
            sub_label = normalize(item.get("subLabel") or item.get("sub_label"))

            if label:
                row["label"] = label
                label_by_id[de_id] = label
            elif question_label:
                label_by_id.setdefault(de_id, question_label)

            if question_label:
                row["questionLabel"] = question_label
            if question_key:
                row["questionKey"] = question_key
            if sub_label:
                row["subLabel"] = sub_label

            items_out.append(row)
            if de_id not in order:
                order.append(de_id)

        if items_out:
            sections_out.append({"name": sec_name, "items": items_out})

    for raw in layout.get("order") or []:
        de_id = normalize(raw)
        if UID_RE.match(de_id) and de_id not in order:
            order.append(de_id)

    if not order:
        return None

    merged_labels = dict(layout.get("labelById") or {})
    for de_id, label in label_by_id.items():
        merged_labels[de_id] = label

    return {
        "sections": sections_out,
        "order": order,
        "labelById": merged_labels,
        "authoritative": bool(layout.get("authoritative", True)),
        "paperDerived": bool(layout.get("paperDerived", False)),
        "paperMatchRatio": layout.get("paperMatchRatio"),
        "curated": bool(layout.get("curated", curated)),
    }


def load_curated_layouts(path: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return out
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return out

    forms_obj: Any = {}
    if isinstance(raw, dict):
        forms_obj = raw.get("forms", raw)

    if not isinstance(forms_obj, dict):
        return out

    for form_id, layout in forms_obj.items():
        fid = normalize(form_id)
        if not UID_RE.match(fid) or not isinstance(layout, dict):
            continue
        normalized_layout = normalize_layout(layout, curated=True)
        if normalized_layout:
            out[fid] = normalized_layout
    return out


def layout_item_metadata(source_layout: dict[str, Any] | None) -> dict[str, dict[str, str]]:
    labels = dict((source_layout or {}).get("labelById") or {})
    question_labels: dict[str, str] = {}
    question_keys: dict[str, str] = {}
    sub_labels: dict[str, str] = {}

    for sec in (source_layout or {}).get("sections") or []:
        for item in sec.get("items") or []:
            de_id = normalize(item.get("de_id") or item.get("deId") or item.get("id"))
            if not UID_RE.match(de_id):
                continue
            label = normalize(item.get("label"))
            question_label = normalize(
                item.get("questionLabel")
                or item.get("question_label")
                or item.get("parentLabel")
                or item.get("parent_label")
            )
            question_key = normalize(item.get("questionKey") or item.get("question_key"))
            sub_label = normalize(item.get("subLabel") or item.get("sub_label"))

            if label:
                labels[de_id] = label
            if question_label:
                question_labels[de_id] = question_label
            if question_key:
                question_keys[de_id] = question_key
            if sub_label:
                sub_labels[de_id] = sub_label
            elif question_label and label and question_label.lower() != label.lower():
                sub_labels[de_id] = label

    return {
        "labelById": labels,
        "questionLabelById": question_labels,
        "questionKeyById": question_keys,
        "subLabelById": sub_labels,
    }


def question_display(
    de_id: str,
    base_q: str,
    sub_q: str,
    question_key_by_id: dict[str, str],
    question_num_by_key: dict[str, int],
    next_num: int,
) -> tuple[str, str, str, int]:
    q_key = normalize(question_key_by_id.get(de_id)) or de_id
    q_index = question_num_by_key.get(q_key)
    if q_index is None:
        q_index = next_num
        question_num_by_key[q_key] = q_index
        next_num += 1
    q_text = f"{q_index}. {base_q}"
    detail = normalize(sub_q)
    if detail and detail.lower() == normalize(base_q).lower():
        detail = ""
    title = q_text if not detail else f"{q_text} - {detail}"
    return q_text, detail, title, next_num


def load_source_layouts(payload_path: Path, preview_dir: Path, curated_layouts_path: Path) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    layouts: dict[str, dict[str, Any]] = {}
    question_map: dict[str, str] = {}

    if payload_path.exists():
        try:
            obj = json.loads(payload_path.read_text(encoding="utf-8"))
            for form in obj.get("dataEntryForms") or []:
                form_id = normalize(form.get("id"))
                if not UID_RE.match(form_id):
                    continue
                parsed_layout = parse_layout_from_html(normalize(form.get("htmlCode")))
                layout = normalize_layout(parsed_layout) or parsed_layout
                if layout.get("order"):
                    layouts[form_id] = layout
                    merge_layout_labels(question_map, layout)
        except Exception:
            pass

    if preview_dir.exists():
        for path in sorted(preview_dir.glob("*.html")):
            text = path.read_text(encoding="utf-8", errors="replace")
            m = FORM_ID_IN_PREVIEW_RE.search(text)
            form_id = normalize(m.group(1)) if m else ""
            parsed_layout = parse_layout_from_html(text)
            layout = normalize_layout(parsed_layout) or parsed_layout
            if UID_RE.match(form_id) and form_id not in layouts and layout.get("order"):
                layouts[form_id] = layout
                merge_layout_labels(question_map, layout)
            else:
                merge_layout_labels(question_map, layout)

    curated_layouts = load_curated_layouts(curated_layouts_path)
    for form_id, layout in curated_layouts.items():
        layouts[form_id] = layout
        merge_layout_labels(question_map, layout)

    return layouts, question_map


def best_label(
    de_id: str,
    de_name: str,
    question_map: dict[str, str],
    stage_name: str = "",
    prefer_de_name: bool = False,
) -> str:
    de_label = clean_de_name(de_name)
    if prefer_de_name:
        return de_label or de_id
    mapped = normalize(question_map.get(de_id))
    if mapped:
        mapped_l = mapped.lower()
        stage_l = normalize(stage_name).lower()
        if mapped_l and mapped_l != stage_l and len(set(mapped_l.split())) > 1:
            return mapped
    return de_label or de_id


def natural_key(text: str) -> tuple[Any, ...]:
    parts = re.split(r"(\d+)", normalize(text).lower())
    out: list[Any] = []
    for part in parts:
        if part.isdigit():
            out.append(int(part))
        else:
            out.append(part)
    return tuple(out)


def canonical_label_from_de_name(name: str) -> str:
    text = clean_de_name(name)
    text = re.sub(r"^\s*(ipdcf|mwlb|uslb)\s*-\s*", "", text, flags=re.IGNORECASE)
    return normalize(text)


def match_tokens(text: str) -> set[str]:
    raw = re.sub(r"[^a-z0-9 ]+", " ", normalize(text).lower())
    words = [w for w in raw.split() if len(w) >= 3 and w not in MATCH_STOP_WORDS and not w.isdigit()]
    return set(words)


def similarity_score(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / max(1, len(a))


def paper_doc_path(form_name: str) -> Path | None:
    filename = PAPER_TOOL_FILE_BY_NAME.get(normalize(form_name))
    if not filename:
        return None
    path = PAPER_TOOL_DIR / filename
    return path if path.exists() else None


def load_paper_lines(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    current_section = "Questions"
    index = 0
    text = path.read_text(encoding="utf-8", errors="ignore")
    for raw in text.splitlines():
        if "w:rsid" in raw.lower() or "xml:space" in raw.lower():
            continue
        line = normalize(html_to_text(raw))
        line = re.sub(r"_+", " ", line).strip()
        if not line:
            continue
        lower = line.lower()
        if any(lower.startswith(prefix) for prefix in PAPER_IGNORE_PREFIXES):
            continue
        heading_candidate = len(line) <= 64 and line.endswith(":") and "?" not in line
        if heading_candidate:
            lower_line = line.lower()
            looks_like_question = bool(
                re.match(r"^(how many|number of|did |is |what |at what|for those|were |was )", lower_line)
            )
            if not looks_like_question:
                current_section = line.rstrip(":").strip() or "Questions"
                continue
        if len(line) < 8 or len(line) > 220:
            continue
        if not re.search(r"[A-Za-z]", line):
            continue
        rows.append({"index": index, "text": line, "section": current_section})
        index += 1
    return rows


def build_paper_layout(
    form_name: str,
    de_items: list[dict[str, str]],
    base_order: list[str],
    fallback_labels: dict[str, str] | None = None,
    min_match_ratio: float = 0.45,
    min_score: float = 0.34,
) -> dict[str, Any] | None:
    doc_path = paper_doc_path(form_name)
    if not doc_path:
        return None

    paper_lines = load_paper_lines(doc_path)
    if not paper_lines:
        return None

    de_by_id = {normalize(x.get("id")): normalize(x.get("name")) for x in de_items if UID_RE.match(normalize(x.get("id")))}
    if not de_by_id:
        return None

    line_tokens: dict[int, set[str]] = {line["index"]: match_tokens(line["text"]) for line in paper_lines}
    candidates: list[tuple[float, str, list[tuple[float, int, dict[str, Any]]]]] = []
    for de_id, de_name in de_by_id.items():
        de_tokens = match_tokens(canonical_label_from_de_name(de_name))
        if not de_tokens:
            continue
        best: list[tuple[float, int, dict[str, Any]]] = []
        for line in paper_lines:
            score = similarity_score(de_tokens, line_tokens.get(line["index"], set()))
            if score <= 0:
                continue
            best.append((score, line["index"], line))
        if best:
            best.sort(key=lambda row: (-row[0], row[1]))
            candidates.append((best[0][0], de_id, best))

    assigned: dict[str, dict[str, Any]] = {}
    used_indexes: set[int] = set()
    for _top_score, de_id, options in sorted(candidates, key=lambda row: row[0], reverse=True):
        for score, idx, line in options:
            if score < min_score:
                break
            if idx in used_indexes:
                continue
            used_indexes.add(idx)
            assigned[de_id] = {
                "score": score,
                "lineIndex": idx,
                "label": normalize(line["text"]),
                "section": normalize(line["section"]) or "Questions",
            }
            break

    if not de_by_id:
        return None
    match_ratio = len(assigned) / max(1, len(de_by_id))
    if match_ratio < min_match_ratio:
        return None

    matched_ids = [de_id for de_id, _meta in sorted(assigned.items(), key=lambda row: row[1]["lineIndex"])]
    ordered_ids = [de_id for de_id in matched_ids if de_id in de_by_id]
    ordered_ids.extend([de_id for de_id in base_order if de_id in de_by_id and de_id not in ordered_ids])
    ordered_ids.extend(sorted([de_id for de_id in de_by_id if de_id not in ordered_ids], key=lambda x: natural_key(de_by_id[x])))

    labels: dict[str, str] = {}
    for de_id in ordered_ids:
        labels[de_id] = (
            normalize((assigned.get(de_id) or {}).get("label"))
            or normalize((fallback_labels or {}).get(de_id))
            or canonical_label_from_de_name(de_by_id[de_id])
            or de_id
        )

    section_to_ids: dict[str, list[str]] = {}
    section_order: list[str] = []
    for de_id in matched_ids:
        sec = normalize((assigned.get(de_id) or {}).get("section")) or "Questions"
        if sec not in section_to_ids:
            section_to_ids[sec] = []
            section_order.append(sec)
        section_to_ids[sec].append(de_id)

    unmatched_ids = [de_id for de_id in ordered_ids if de_id not in assigned]
    if unmatched_ids:
        section_to_ids.setdefault("Additional Questions", []).extend(unmatched_ids)
        if "Additional Questions" not in section_order:
            section_order.append("Additional Questions")

    sections: list[dict[str, Any]] = []
    for sec_name in section_order:
        sec_ids = section_to_ids.get(sec_name) or []
        if not sec_ids:
            continue
        sections.append(
            {
                "name": sec_name,
                "items": [{"de_id": de_id, "label": labels.get(de_id, de_id)} for de_id in sec_ids],
            }
        )

    if not sections:
        sections = [
            {
                "name": "Questions",
                "items": [{"de_id": de_id, "label": labels.get(de_id, de_id)} for de_id in ordered_ids],
            }
        ]

    return {
        "sections": sections,
        "order": ordered_ids,
        "labelById": labels,
        "authoritative": True,
        "paperDerived": True,
        "paperMatchRatio": round(match_ratio, 3),
    }


def build_numeric_layout(
    de_items: list[dict[str, str]],
    section_name: str = "Questions",
) -> dict[str, Any] | None:
    rows = [
        {"id": normalize(x.get("id")), "name": normalize(x.get("name"))}
        for x in de_items
        if UID_RE.match(normalize(x.get("id")))
    ]
    if not rows:
        return None
    ordered_rows = sorted(rows, key=lambda row: natural_key(canonical_label_from_de_name(row["name"])))
    order = [row["id"] for row in ordered_rows]
    label_by_id = {row["id"]: canonical_label_from_de_name(row["name"]) or row["id"] for row in ordered_rows}
    return {
        "sections": [{"name": section_name, "items": [{"de_id": de_id, "label": label_by_id[de_id]} for de_id in order]}],
        "order": order,
        "labelById": label_by_id,
        "authoritative": True,
        "paperDerived": False,
        "paperMatchRatio": 0.0,
    }


def build_dataset_form_html(
    dataset: dict[str, Any],
    css: str,
    question_map: dict[str, str],
    source_layout: dict[str, Any] | None,
) -> tuple[str, list[str]]:
    ds_name = normalize(dataset.get("name"))
    dse = dataset.get("dataSetElements") or []
    sections = dataset.get("sections") or []
    default_cocs = (((dataset.get("categoryCombo") or {}).get("categoryOptionCombos")) or [])

    de_by_id: dict[str, dict[str, Any]] = {}
    de_order: list[str] = []
    for item in dse:
        de = item.get("dataElement") or {}
        de_id = normalize(de.get("id"))
        if UID_RE.match(de_id) and de_id not in de_by_id:
            de_by_id[de_id] = de
            de_order.append(de_id)

    src_order = [de_id for de_id in (source_layout or {}).get("order", []) if de_id in de_by_id]
    src_rank = {de_id: i for i, de_id in enumerate(src_order)}
    de_rank = {de_id: i for i, de_id in enumerate(de_order)}
    source_meta = layout_item_metadata(source_layout)
    label_by_id = source_meta.get("labelById") or {}
    question_label_by_id = source_meta.get("questionLabelById") or {}
    question_key_by_id = source_meta.get("questionKeyById") or {}
    sub_label_by_id = source_meta.get("subLabelById") or {}

    section_rows: list[tuple[str, list[str]]] = []
    assigned: set[str] = set()

    # Primary ordering/grouping from source layout when available.
    if source_layout:
        for sec in source_layout.get("sections") or []:
            sec_name = normalize(sec.get("name")) or "Section"
            ids = []
            for item in sec.get("items") or []:
                de_id = normalize(item.get("de_id"))
                if de_id in de_by_id and de_id not in assigned:
                    assigned.add(de_id)
                    ids.append(de_id)
            if ids:
                section_rows.append((sec_name, ids))

    # Fallback to explicit dataset sections from metadata.
    if not section_rows:
        for sec in sections:
            sec_name = normalize(sec.get("name")) or "Section"
            row_ids: list[str] = []
            for de in sec.get("dataElements") or []:
                de_id = normalize(de.get("id"))
                if de_id in de_by_id and de_id not in assigned:
                    assigned.add(de_id)
                    row_ids.append(de_id)
            if row_ids:
                row_ids = sorted(row_ids, key=lambda x: (src_rank.get(x, 10**6), de_rank.get(x, 10**6)))
                section_rows.append((sec_name, row_ids))

    remaining = [de_id for de_id in de_order if de_id not in assigned]
    if remaining:
        remaining = sorted(remaining, key=lambda x: (src_rank.get(x, 10**6), de_rank.get(x, 10**6)))
        section_rows.append(("Additional Indicators", remaining))
    if not section_rows:
        section_rows.append(("Questions", sorted(de_order, key=lambda x: (src_rank.get(x, 10**6), de_rank.get(x, 10**6)))))

    lines: list[str] = []
    expected_ids: list[str] = []
    lines.append("<div class='pocus-form'>")
    lines.append("<style>")
    lines.append(css)
    lines.append("</style>")
    lines.append(f"<h2 class='pocus-head'>{html.escape(ds_name)}</h2>")
    lines.append("<p class='pocus-sub'>POCUS - Dataset data collection tool</p>")

    next_question_num = 1
    question_num_by_key: dict[str, int] = {}
    subletter_by_key: dict[str, dict[str, str]] = {}
    last_q_key: str = ""
    for sec_name, sec_de_ids in section_rows:
        de_cocs: dict[str, list[dict[str, Any]]] = {}
        block_order: list[dict[str, Any]] = []
        coc_name_by_id: dict[str, str] = {}

        for de_id in sec_de_ids:
            de = de_by_id[de_id]
            cocs = ordered_unique((de.get("categoryCombo") or {}).get("categoryOptionCombos") or default_cocs)
            valid_cocs = [c for c in cocs if UID_RE.match(normalize(c.get("id")))]
            if not valid_cocs and default_cocs:
                valid_cocs = [c for c in ordered_unique(default_cocs) if UID_RE.match(normalize(c.get("id")))]
            de_cocs[de_id] = valid_cocs
            for c in valid_cocs:
                coc_name_by_id[normalize(c.get("id"))] = normalize(c.get("name")) or "default"
            coc_ids = tuple(normalize(c.get("id")) for c in valid_cocs)
            if len(coc_ids) > 1 and coc_ids:
                block_type = "group"
                block_key = coc_ids
            else:
                block_type = "single"
                block_key = ("single",)
            if block_order and block_order[-1]["type"] == block_type and block_order[-1]["key"] == block_key:
                block_order[-1]["de_ids"].append(de_id)
            else:
                block_order.append({"type": block_type, "key": block_key, "de_ids": [de_id]})

        lines.append("<section class='pocus-sec'>")
        lines.append(f"<h3>{html.escape(sec_name)}</h3>")
        lines.append("<div class='pocus-instr'>Enter values according to each question layout below.</div>")

        for block in block_order:
            if block["type"] == "single":
                lines.append("<table class='pocus-table'>")
                lines.append("<tr><th style='width:70%'>Question</th><th>Response</th></tr>")
                de_ids = block["de_ids"]
                i = 0
                while i < len(de_ids):
                    de_id = de_ids[i]
                    de = de_by_id[de_id]
                    cocs = de_cocs.get(de_id) or []
                    coc_id = normalize(cocs[0].get("id")) if cocs else ""
                    if not UID_RE.match(coc_id):
                        i += 1
                        continue

                    de_name = normalize(de.get("name"))
                    inferred_key = infer_group_key_from_de_name(de_name)
                    if inferred_key and de_id not in question_key_by_id:
                        question_key_by_id[de_id] = inferred_key

                    colon_key, colon_label, colon_detail = infer_colon_group_from_de_name(de_name)
                    if colon_key:
                        question_key_by_id.setdefault(de_id, colon_key)
                        question_label_by_id.setdefault(de_id, colon_label)
                        sub_label_by_id.setdefault(de_id, colon_detail)

                    raw_label = (
                        normalize(question_label_by_id.get(de_id))
                        or normalize(label_by_id.get(de_id))
                        or best_label(de_id, de_name, question_map)
                    )
                    inferred_parent, inferred_sub = infer_parent_and_sub_from_label(raw_label)
                    base_q = normalize(question_label_by_id.get(de_id)) or inferred_parent or raw_label
                    sub_q = normalize(sub_label_by_id.get(de_id)) or inferred_sub

                    base_prefix, nested_prefix = extract_hierarchy_prefix_from_de_name(de_name)
                    explicit_prefix = (f"{base_prefix} {nested_prefix}".strip()).strip() if base_prefix else ""
                    blocks_grouping = numbering_blocks_grouping(base_prefix, nested_prefix)

                    auto_key = stable_question_key(inferred_parent) if (inferred_parent and inferred_sub and not blocks_grouping) else ""
                    q_key = normalize(question_key_by_id.get(de_id)) or auto_key or de_id
                    is_group_item = bool(sub_q) and bool(normalize(question_key_by_id.get(de_id)) or auto_key) and not blocks_grouping
                    if not is_group_item:
                        q_idx, next_question_num = ensure_question_index(q_key, question_num_by_key, next_question_num)
                        prefix = explicit_prefix or f"{q_idx}."
                        q_body = display_text_core(base_q)
                        q_cell = render_q_line(prefix, q_body)
                        if sub_q:
                            q_cell += render_sub_line("", display_text_core(sub_q))
                        q_title = f"{prefix} {q_body}".strip()
                        display_label = base_q if not sub_q else f"{base_q} - {sub_q}"
                        field_id = f"{de_id}-{coc_id}-val"
                        expected_ids.append(field_id)
                        lines.append(
                            "<tr>"
                            f"<td>{q_cell}</td>"
                            f"<td><input id=\"{field_id}\" name=\"entryfield\" class=\"entryfield\" "
                            f"title=\"{html.escape(q_title)}\" value=\"\" placeholder=\"\" /></td>"
                            "</tr>"
                        )
                        i += 1
                        continue

                    # Grouped run (matrix/multi-select blocks) rendered with a group header.
                    run: list[str] = []
                    j = i
                    while j < len(de_ids):
                        de_id2 = de_ids[j]
                        de2 = de_by_id[de_id2]
                        de2_name = normalize(de2.get("name"))
                        bp2, np2 = extract_hierarchy_prefix_from_de_name(de2_name)
                        if numbering_blocks_grouping(bp2, np2):
                            break
                        raw2 = (
                            normalize(question_label_by_id.get(de_id2))
                            or normalize(label_by_id.get(de_id2))
                            or best_label(de_id2, de2_name, question_map)
                        )
                        p2, s2 = infer_parent_and_sub_from_label(raw2)
                        auto_key2 = stable_question_key(p2) if (p2 and s2 and not numbering_blocks_grouping(bp2, np2)) else ""
                        q_key2 = normalize(question_key_by_id.get(de_id2)) or auto_key2 or de_id2
                        bq2 = normalize(question_label_by_id.get(de_id2)) or p2 or raw2
                        sq2 = normalize(sub_label_by_id.get(de_id2)) or s2
                        if q_key2 != q_key or not sq2:
                            break
                        run.append(de_id2)
                        j += 1

                    q_idx, next_question_num = ensure_question_index(q_key, question_num_by_key, next_question_num)
                    group_prefix = f"{q_idx}."
                    group_title = display_text_core(base_q)
                    lines.append(
                        "<tr class='pocus-group-row'>"
                        f"<td colspan='2'><div class='pocus-group-title'>"
                        f"<span class='pocus-qprefix'>{html.escape(group_prefix)}</span>"
                        f"<span>{html.escape(group_title)}</span>"
                        "</div></td></tr>"
                    )

                    run_value_types = {normalize((de_by_id[r].get("valueType"))) for r in run}
                    grid_mode = run and run_value_types == {"TRUE_ONLY"}
                    if grid_mode:
                        grid_items: list[str] = []
                        for de_run in run:
                            de_r = de_by_id[de_run]
                            cocs_r = de_cocs.get(de_run) or []
                            coc_id_r = normalize(cocs_r[0].get("id")) if cocs_r else ""
                            if not UID_RE.match(coc_id_r):
                                continue
                            raw_r = (
                                normalize(question_label_by_id.get(de_run))
                                or normalize(label_by_id.get(de_run))
                                or best_label(de_run, normalize(de_r.get("name")), question_map)
                            )
                            p_r, s_r = infer_parent_and_sub_from_label(raw_r)
                            sub_r = normalize(sub_label_by_id.get(de_run)) or s_r
                            sub_letter = alloc_subletter(q_key, sub_r, subletter_by_key)
                            sub_prefix = f"{q_idx}{sub_letter}."
                            field_id = f"{de_run}-{coc_id_r}-val"
                            expected_ids.append(field_id)
                            display_label = f"{base_q} - {sub_r}"
                            q_title = f"{group_prefix} {group_title} - {sub_prefix} {display_text_core(sub_r)}".strip()
                            grid_items.append(
                                "<div class='pocus-grid-item'>"
                                f"<div class='pocus-grid-label'><span class='pocus-qprefix'>{html.escape(sub_prefix)}</span>"
                                f"<span>{html.escape(display_text_core(sub_r))}</span></div>"
                                f"<input class='entryfield pocus-grid-input' id=\"{field_id}\" name=\"entryfield\" "
                                f"title=\"{html.escape(q_title)}\" value=\"\" placeholder=\"\" />"
                                "</div>"
                            )
                        lines.append("<tr><td colspan='2'>")
                        lines.append("<div class='pocus-grid'>")
                        lines.extend(grid_items)
                        lines.append("</div>")
                        lines.append("</td></tr>")
                    else:
                        for de_run in run:
                            de_r = de_by_id[de_run]
                            cocs_r = de_cocs.get(de_run) or []
                            coc_id_r = normalize(cocs_r[0].get("id")) if cocs_r else ""
                            if not UID_RE.match(coc_id_r):
                                continue
                            raw_r = (
                                normalize(question_label_by_id.get(de_run))
                                or normalize(label_by_id.get(de_run))
                                or best_label(de_run, normalize(de_r.get("name")), question_map)
                            )
                            p_r, s_r = infer_parent_and_sub_from_label(raw_r)
                            sub_r = normalize(sub_label_by_id.get(de_run)) or s_r
                            sub_letter = alloc_subletter(q_key, sub_r, subletter_by_key)
                            sub_prefix = f"{q_idx}{sub_letter}."
                            q_cell = render_q_line(sub_prefix, display_text_core(sub_r), subrow=True)
                            display_label = f"{base_q} - {sub_r}"
                            q_title = f"{group_prefix} {group_title} - {sub_prefix} {display_text_core(sub_r)}".strip()
                            field_id = f"{de_run}-{coc_id_r}-val"
                            expected_ids.append(field_id)
                            lines.append(
                                "<tr>"
                                f"<td>{q_cell}</td>"
                                f"<td><input id=\"{field_id}\" name=\"entryfield\" class=\"entryfield\" "
                                f"title=\"{html.escape(q_title)}\" value=\"\" placeholder=\"\" /></td>"
                                "</tr>"
                            )

                    i = j
                lines.append("</table>")
                continue

            coc_ids = block["key"]
            lines.append("<div class='pocus-table-wrap'>")
            lines.append("<table class='pocus-table'>")
            header = ['<tr><th style="width:40%">Question</th>']
            for coc_id in coc_ids:
                header.append(f"<th class='pocus-col'>{html.escape(coc_name_by_id.get(coc_id, 'category'))}</th>")
            header.append("</tr>")
            lines.append("".join(header))
            de_ids = block["de_ids"]
            i = 0
            colspan = 1 + len(coc_ids)
            while i < len(de_ids):
                de_id = de_ids[i]
                de = de_by_id[de_id]
                de_name = normalize(de.get("name"))
                inferred_key = infer_group_key_from_de_name(de_name)
                if inferred_key and de_id not in question_key_by_id:
                    question_key_by_id[de_id] = inferred_key

                colon_key, colon_label, colon_detail = infer_colon_group_from_de_name(de_name)
                if colon_key:
                    question_key_by_id.setdefault(de_id, colon_key)
                    question_label_by_id.setdefault(de_id, colon_label)
                    sub_label_by_id.setdefault(de_id, colon_detail)

                raw_label = (
                    normalize(question_label_by_id.get(de_id))
                    or normalize(label_by_id.get(de_id))
                    or best_label(de_id, de_name, question_map)
                )
                inferred_parent, inferred_sub = infer_parent_and_sub_from_label(raw_label)
                base_q = normalize(question_label_by_id.get(de_id)) or inferred_parent or raw_label
                sub_q = normalize(sub_label_by_id.get(de_id)) or inferred_sub

                base_prefix, nested_prefix = extract_hierarchy_prefix_from_de_name(de_name)
                explicit_prefix = (f"{base_prefix} {nested_prefix}".strip()).strip() if base_prefix else ""

                blocks_grouping = numbering_blocks_grouping(base_prefix, nested_prefix)
                auto_key = stable_question_key(inferred_parent) if (inferred_parent and inferred_sub and not blocks_grouping) else ""
                q_key = normalize(question_key_by_id.get(de_id)) or auto_key or de_id
                is_group_item = bool(sub_q) and bool(normalize(question_key_by_id.get(de_id)) or auto_key) and not blocks_grouping

                if not is_group_item:
                    q_idx, next_question_num = ensure_question_index(q_key, question_num_by_key, next_question_num)
                    prefix = explicit_prefix or f"{q_idx}."
                    q_body = display_text_core(base_q)
                    q_cell = render_q_line(prefix, q_body)
                    if sub_q:
                        q_cell += render_sub_line("", display_text_core(sub_q))
                    display_label = base_q if not sub_q else f"{base_q} - {sub_q}"
                    q_title = f"{prefix} {q_body}".strip()
                    row = [f"<tr><td>{q_cell}</td>"]
                    supported = {normalize(c.get("id")) for c in (de_cocs.get(de_id) or [])}
                    for coc_id in coc_ids:
                        if coc_id in supported:
                            field_id = f"{de_id}-{coc_id}-val"
                            expected_ids.append(field_id)
                            row.append(
                                f"<td><input id=\"{field_id}\" name=\"entryfield\" class=\"entryfield\" "
                                f"title=\"{html.escape(q_title)}\" value=\"\" placeholder=\"\" /></td>"
                            )
                        else:
                            row.append("<td class='pocus-empty'></td>")
                    row.append("</tr>")
                    lines.append("".join(row))
                    i += 1
                    continue

                # Grouped run with header row spanning columns.
                run: list[str] = []
                j = i
                while j < len(de_ids):
                    de_id2 = de_ids[j]
                    de2 = de_by_id[de_id2]
                    de2_name = normalize(de2.get("name"))
                    bp2, np2 = extract_hierarchy_prefix_from_de_name(de2_name)
                    if numbering_blocks_grouping(bp2, np2):
                        break
                    raw2 = (
                        normalize(question_label_by_id.get(de_id2))
                        or normalize(label_by_id.get(de_id2))
                        or best_label(de_id2, de2_name, question_map)
                    )
                    p2, s2 = infer_parent_and_sub_from_label(raw2)
                    auto_key2 = stable_question_key(p2) if (p2 and s2 and not numbering_blocks_grouping(bp2, np2)) else ""
                    q_key2 = normalize(question_key_by_id.get(de_id2)) or auto_key2 or de_id2
                    bq2 = normalize(question_label_by_id.get(de_id2)) or p2 or raw2
                    sq2 = normalize(sub_label_by_id.get(de_id2)) or s2
                    if q_key2 != q_key or not sq2 or normalize(bq2).lower() != normalize(base_q).lower():
                        break
                    run.append(de_id2)
                    j += 1

                q_idx, next_question_num = ensure_question_index(q_key, question_num_by_key, next_question_num)
                group_prefix = f"{q_idx}."
                group_title = display_text_core(base_q)
                lines.append(
                    "<tr class='pocus-group-row'>"
                    f"<td colspan='{colspan}'><div class='pocus-group-title'>"
                    f"<span class='pocus-qprefix'>{html.escape(group_prefix)}</span>"
                    f"<span>{html.escape(group_title)}</span>"
                    "</div></td></tr>"
                )
                for de_run in run:
                    de_r = de_by_id[de_run]
                    de_r_name = normalize(de_r.get("name"))
                    raw_r = (
                        normalize(question_label_by_id.get(de_run))
                        or normalize(label_by_id.get(de_run))
                        or best_label(de_run, de_r_name, question_map)
                    )
                    _p_r, s_r = infer_parent_and_sub_from_label(raw_r)
                    sub_r = normalize(sub_label_by_id.get(de_run)) or s_r
                    sub_letter = alloc_subletter(q_key, sub_r, subletter_by_key)
                    sub_prefix = f"{q_idx}{sub_letter}."
                    q_cell = render_q_line(sub_prefix, display_text_core(sub_r), subrow=True)
                    display_label = f"{base_q} - {sub_r}"
                    q_title = f"{group_prefix} {group_title} - {sub_prefix} {display_text_core(sub_r)}".strip()
                    row = [f"<tr><td>{q_cell}</td>"]
                    supported = {normalize(c.get("id")) for c in (de_cocs.get(de_run) or [])}
                    for coc_id in coc_ids:
                        if coc_id in supported:
                            field_id = f"{de_run}-{coc_id}-val"
                            expected_ids.append(field_id)
                            row.append(
                                f"<td><input id=\"{field_id}\" name=\"entryfield\" class=\"entryfield\" "
                                f"title=\"{html.escape(q_title)}\" value=\"\" placeholder=\"\" /></td>"
                            )
                        else:
                            row.append("<td class='pocus-empty'></td>")
                    row.append("</tr>")
                    lines.append("".join(row))

                i = j
            lines.append("</table>")
            lines.append("</div>")

        if not block_order:
            lines.append("<table class='pocus-table'><tr><th>Question</th><th>Response</th></tr></table>")

        lines.append("</section>")

    lines.append("</div>")
    return "\n".join(lines), sorted(set(expected_ids))


def build_stage_form_html(
    stage: dict[str, Any],
    css: str,
    question_map: dict[str, str],
    source_layout: dict[str, Any] | None,
    tracker_program_id: str,
) -> tuple[str, list[str], list[dict[str, Any]], dict[str, Any]]:
    stage_id = normalize(stage.get("id"))
    stage_name = normalize(stage.get("name"))
    links = stage.get("programStageDataElements") or []

    link_by_de_id: dict[str, dict[str, Any]] = {}
    de_by_id: dict[str, dict[str, Any]] = {}
    current_order: list[str] = []
    for link in sorted(links, key=lambda x: (x.get("sortOrder") if isinstance(x.get("sortOrder"), int) else 10**6, normalize((x.get("dataElement") or {}).get("id")))):
        de = link.get("dataElement") or {}
        de_id = normalize(de.get("id"))
        if UID_RE.match(de_id) and de_id not in link_by_de_id:
            link_by_de_id[de_id] = link
            de_by_id[de_id] = de
            current_order.append(de_id)

    source_order = [de_id for de_id in (source_layout or {}).get("order", []) if UID_RE.match(de_id)]
    source_meta = layout_item_metadata(source_layout)
    source_labels = source_meta.get("labelById") or {}
    question_label_by_id = source_meta.get("questionLabelById") or {}
    question_key_by_id = source_meta.get("questionKeyById") or {}
    sub_label_by_id = source_meta.get("subLabelById") or {}
    source_authoritative = bool((source_layout or {}).get("authoritative"))

    stage_lower = stage_name.lower()
    is_osce = "osce" in stage_lower
    is_qualitative = "qualitative" in stage_lower
    source_expand = bool(source_order and len(source_order) > len(current_order) and (is_osce or is_qualitative))

    if source_authoritative and source_order:
        ordered_ids = list(source_order)
    elif is_qualitative and source_order:
        ordered_ids = list(source_order)
    elif source_expand:
        ordered_ids = source_order + [de_id for de_id in current_order if de_id not in source_order]
    else:
        ordered_ids = [de_id for de_id in source_order if de_id in link_by_de_id]
        ordered_ids += [de_id for de_id in current_order if de_id not in ordered_ids]

    for de_id in ordered_ids:
        if de_id not in de_by_id:
            fallback_name = normalize(source_labels.get(de_id)) or normalize(question_map.get(de_id)) or de_id
            de_by_id[de_id] = {"id": de_id, "name": fallback_name}

    section_rows: list[tuple[str, list[str]]] = []
    assigned: set[str] = set()

    # Primary ordering/grouping from source layout when available.
    if source_layout and source_layout.get("sections"):
        for sec in source_layout.get("sections") or []:
            sec_name = normalize(sec.get("name")) or "Section"
            ids: list[str] = []
            for item in sec.get("items") or []:
                de_id = normalize(item.get("de_id"))
                if de_id in ordered_ids and de_id not in assigned:
                    assigned.add(de_id)
                    ids.append(de_id)
            if ids:
                section_rows.append((sec_name, ids))

    # Fallback to stage section metadata.
    if not section_rows:
        sec_defs = sorted(stage.get("programStageSections") or [], key=lambda s: s.get("sortOrder") if isinstance(s.get("sortOrder"), int) else 10**6)
        for sec in sec_defs:
            sec_name = normalize(sec.get("name")) or "Section"
            ids = []
            for de in sec.get("dataElements") or []:
                de_id = normalize(de.get("id"))
                if de_id in ordered_ids and de_id not in assigned:
                    assigned.add(de_id)
                    ids.append(de_id)
            if ids:
                section_rows.append((sec_name, ids))

    remaining = [de_id for de_id in ordered_ids if de_id not in assigned]
    if remaining:
        section_rows.append(("Additional Questions", remaining))
    if not section_rows:
        section_rows.append(("Questions", ordered_ids))

    program_id = normalize(stage.get("_programId"))
    prefer_de_name = program_id == tracker_program_id or any(key in stage_lower for key in ["pretest", "post-test", "posttest", "osce"])

    lines: list[str] = []
    expected_ids: list[str] = []
    lines.append("<div class='pocus-form'>")
    lines.append("<style>")
    lines.append(css)
    lines.append("</style>")
    lines.append(f"<h2 class='pocus-head'>{html.escape(stage_name)}</h2>")
    lines.append(f"<p class='pocus-sub'>{html.escape(stage_name)} - data collection tool</p>")

    def stage_entryfield(de_id: str, title: str, label: str) -> str:
        safe_title = html.escape(title)
        safe_value = html.escape(f"[ {label} ]")
        return (
            f'<input id="{stage_id}-{de_id}-val" name="entryfield" '
            f'title="{safe_title}" value="{safe_value}" />'
        )

    next_question_num = 1
    question_num_by_key: dict[str, int] = {}
    subletter_by_key: dict[str, dict[str, str]] = {}
    for sec_name, sec_ids in section_rows:
        lines.append("<section class='pocus-sec'>")
        lines.append(f"<h3>{html.escape(sec_name)}</h3>")
        lines.append("<table class='pocus-table'>")
        lines.append("<tr><th style='width:68%'>Question</th><th>Response</th></tr>")
        i = 0
        while i < len(sec_ids):
            de_id = sec_ids[i]
            de = de_by_id[de_id]
            de_name = normalize(de.get("name"))

            inferred_key = infer_group_key_from_de_name(de_name)
            if inferred_key and de_id not in question_key_by_id:
                question_key_by_id[de_id] = inferred_key

            colon_key, colon_label, colon_detail = infer_colon_group_from_de_name(de_name)
            if colon_key:
                question_key_by_id.setdefault(de_id, colon_key)
                question_label_by_id.setdefault(de_id, colon_label)
                sub_label_by_id.setdefault(de_id, colon_detail)

            raw_label = normalize(source_labels.get(de_id)) or best_label(
                de_id,
                de_name,
                question_map,
                stage_name=stage_name,
                prefer_de_name=prefer_de_name,
            )
            inferred_parent, inferred_sub = infer_parent_and_sub_from_label(raw_label)
            base_q = normalize(question_label_by_id.get(de_id)) or inferred_parent or raw_label
            sub_q = normalize(sub_label_by_id.get(de_id)) or inferred_sub

            base_prefix, nested_prefix = extract_hierarchy_prefix_from_de_name(de_name)
            explicit_prefix = (f"{base_prefix} {nested_prefix}".strip()).strip() if base_prefix else ""
            blocks_grouping = numbering_blocks_grouping(base_prefix, nested_prefix)
            auto_key = stable_question_key(inferred_parent) if (inferred_parent and inferred_sub and not blocks_grouping) else ""
            q_key = normalize(question_key_by_id.get(de_id)) or auto_key or de_id
            is_group_item = bool(sub_q) and bool(normalize(question_key_by_id.get(de_id)) or auto_key) and not blocks_grouping

            if not is_group_item:
                q_idx, next_question_num = ensure_question_index(q_key, question_num_by_key, next_question_num)
                prefix = explicit_prefix or f"{q_idx}."
                q_body = display_text_core(base_q)
                q_cell = render_q_line(prefix, q_body)
                if sub_q:
                    q_cell += render_sub_line("", display_text_core(sub_q))
                q_title = f"{prefix} {q_body}".strip()
                display_label = base_q if not sub_q else f"{base_q} - {sub_q}"
                field_id = f"{de_id}-val"
                expected_ids.append(field_id)
                lines.append(
                    "<tr>"
                    f"<td>{q_cell}</td>"
                    f"<td>{stage_entryfield(de_id, q_title, display_label)}</td>"
                    "</tr>"
                )
                i += 1
                continue

            # Grouped run rendered with group header and sublabels.
            run: list[str] = []
            j = i
            while j < len(sec_ids):
                de_id2 = sec_ids[j]
                de2 = de_by_id[de_id2]
                de2_name = normalize(de2.get("name"))
                bp2, np2 = extract_hierarchy_prefix_from_de_name(de2_name)
                if numbering_blocks_grouping(bp2, np2):
                    break
                raw2 = normalize(source_labels.get(de_id2)) or best_label(
                    de_id2,
                    de2_name,
                    question_map,
                    stage_name=stage_name,
                    prefer_de_name=prefer_de_name,
                )
                p2, s2 = infer_parent_and_sub_from_label(raw2)
                auto_key2 = stable_question_key(p2) if (p2 and s2 and not numbering_blocks_grouping(bp2, np2)) else ""
                q_key2 = normalize(question_key_by_id.get(de_id2)) or auto_key2 or de_id2
                bq2 = normalize(question_label_by_id.get(de_id2)) or p2 or raw2
                sq2 = normalize(sub_label_by_id.get(de_id2)) or s2
                if q_key2 != q_key or not sq2 or normalize(bq2).lower() != normalize(base_q).lower():
                    break
                run.append(de_id2)
                j += 1

            q_idx, next_question_num = ensure_question_index(q_key, question_num_by_key, next_question_num)
            group_prefix = f"{q_idx}."
            group_title = display_text_core(base_q)
            lines.append(
                "<tr class='pocus-group-row'>"
                f"<td colspan='2'><div class='pocus-group-title'>"
                f"<span class='pocus-qprefix'>{html.escape(group_prefix)}</span>"
                f"<span>{html.escape(group_title)}</span>"
                "</div></td></tr>"
            )

            run_value_types = {normalize((de_by_id[r].get("valueType"))) for r in run}
            grid_mode = run and run_value_types == {"TRUE_ONLY"}
            if grid_mode:
                grid_items: list[str] = []
                for de_run in run:
                    de_r = de_by_id[de_run]
                    de_r_name = normalize(de_r.get("name"))
                    raw_r = normalize(source_labels.get(de_run)) or best_label(
                        de_run,
                        de_r_name,
                        question_map,
                        stage_name=stage_name,
                        prefer_de_name=prefer_de_name,
                    )
                    _p_r, s_r = infer_parent_and_sub_from_label(raw_r)
                    sub_r = normalize(sub_label_by_id.get(de_run)) or s_r
                    sub_letter = alloc_subletter(q_key, sub_r, subletter_by_key)
                    sub_prefix = f"{q_idx}{sub_letter}."
                    field_id = f"{de_run}-val"
                    expected_ids.append(field_id)
                    display_label = f"{base_q} - {sub_r}"
                    q_title = f"{group_prefix} {group_title} - {sub_prefix} {display_text_core(sub_r)}".strip()
                    grid_items.append(
                        "<div class='pocus-grid-item'>"
                        f"<div class='pocus-grid-label'><span class='pocus-qprefix'>{html.escape(sub_prefix)}</span>"
                        f"<span>{html.escape(display_text_core(sub_r))}</span></div>"
                        f"<div class='pocus-grid-input'>{stage_entryfield(de_run, q_title, display_label)}</div>"
                        "</div>"
                    )
                lines.append("<tr><td colspan='2'>")
                lines.append("<div class='pocus-grid'>")
                lines.extend(grid_items)
                lines.append("</div>")
                lines.append("</td></tr>")
            else:
                for de_run in run:
                    de_r = de_by_id[de_run]
                    de_r_name = normalize(de_r.get("name"))
                    raw_r = normalize(source_labels.get(de_run)) or best_label(
                        de_run,
                        de_r_name,
                        question_map,
                        stage_name=stage_name,
                        prefer_de_name=prefer_de_name,
                    )
                    _p_r, s_r = infer_parent_and_sub_from_label(raw_r)
                    sub_r = normalize(sub_label_by_id.get(de_run)) or s_r
                    sub_letter = alloc_subletter(q_key, sub_r, subletter_by_key)
                    sub_prefix = f"{q_idx}{sub_letter}."
                    q_cell = render_q_line(sub_prefix, display_text_core(sub_r), subrow=True)
                    q_title = f"{group_prefix} {group_title} - {sub_prefix} {display_text_core(sub_r)}".strip()
                    display_label = f"{base_q} - {sub_r}"
                    field_id = f"{de_run}-val"
                    expected_ids.append(field_id)
                    lines.append(
                        "<tr>"
                        f"<td>{q_cell}</td>"
                        f"<td>{stage_entryfield(de_run, q_title, display_label)}</td>"
                        "</tr>"
                    )

            i = j
        lines.append("</table>")
        lines.append("</section>")

    lines.append("</div>")

    link_payload: list[dict[str, Any]] = []
    for i, de_id in enumerate(ordered_ids, start=1):
        old = link_by_de_id.get(de_id) or {}
        compulsory = bool(old.get("compulsory", True if (is_osce and source_expand) else False))
        link_payload.append(
            {
                "dataElement": {"id": de_id},
                "sortOrder": i,
                "compulsory": compulsory,
            }
        )

    audit = {
        "sourceExpanded": source_expand,
        "osceExpanded": bool(is_osce and source_expand),
        "qualitativeExpanded": bool(is_qualitative and source_expand),
        "orderedCount": len(ordered_ids),
        "sourceOrderUsed": len(source_order),
    }
    return "\n".join(lines), sorted(set(expected_ids)), link_payload, audit


def build_merged_test_stage_form_html(
    stage: dict[str, Any],
    css: str,
) -> tuple[str, list[str], list[dict[str, Any]], dict[str, Any]]:
    stage_name = normalize(stage.get("name")) or "POCUS - Test"
    links = sorted(
        [x for x in (stage.get("programStageDataElements") or []) if isinstance(x, dict)],
        key=lambda row: row.get("sortOrder") if isinstance(row.get("sortOrder"), int) else 10**6,
    )

    selector_de_id = ""
    pre_ids: list[str] = []
    post_ids: list[str] = []
    other_ids: list[str] = []
    de_by_id: dict[str, dict[str, Any]] = {}
    compulsory_by_id: dict[str, bool] = {}

    for link in links:
        de = link.get("dataElement") or {}
        de_id = normalize(de.get("id"))
        if not UID_RE.match(de_id):
            continue
        de_by_id[de_id] = de
        compulsory_by_id[de_id] = bool(link.get("compulsory"))
        de_name = normalize(de.get("name"))
        option_set_name = normalize((de.get("optionSet") or {}).get("name"))
        if option_set_name == MERGED_TEST_SELECTOR_OPTIONSET or "pre-test or post test" in de_name.lower():
            selector_de_id = de_id
            continue
        lowered = de_name.lower()
        if "pre-test" in lowered:
            pre_ids.append(de_id)
        elif "post-test" in lowered or "post test" in lowered:
            post_ids.append(de_id)
        else:
            other_ids.append(de_id)

    ordered_ids: list[str] = []
    if selector_de_id:
        ordered_ids.append(selector_de_id)
    ordered_ids.extend(pre_ids)
    ordered_ids.extend(post_ids)
    ordered_ids.extend(other_ids)

    lines: list[str] = []
    expected_ids: list[str] = []
    def stage_entryfield(de_id: str, title: str, label: str) -> str:
        safe_title = html.escape(title)
        safe_value = html.escape(f"[ {label} ]")
        return (
            f'<input id="{stage_id}-{de_id}-val" name="entryfield" '
            f'title="{safe_title}" value="{safe_value}" />'
        )
    lines.append("<div class='pocus-form'>")
    lines.append("<style>")
    lines.append(css)
    lines.append("</style>")
    lines.append(f"<h2 class='pocus-head'>{html.escape(stage_name)}</h2>")
    lines.append("<p class='pocus-sub'>Select the test type first. Only the matching question block should remain visible.</p>")

    def add_section(section_name: str, de_ids: list[str], section_key: str = "") -> None:
        if not de_ids:
            return
        attrs = " class='pocus-sec'"
        if section_key:
            attrs = f" class='pocus-sec pocus-conditional-section' data-test-section='{section_key}'"
        lines.append(f"<section{attrs}>")
        lines.append(f"<h3>{html.escape(section_name)}</h3>")
        lines.append("<table class='pocus-table'>")
        lines.append("<tr><th style='width:68%'>Question</th><th>Response</th></tr>")
        for idx, de_id in enumerate(de_ids, start=1):
            de = de_by_id[de_id]
            label = normalize(de.get("formName")) or normalize(de.get("name")) or de_id
            field_id = f"{de_id}-val"
            expected_ids.append(field_id)
            prefix = f"{idx}." if section_key else ""
            q_cell = render_q_line(prefix, display_text_core(label))
            lines.append(
                "<tr>"
                f"<td>{q_cell}</td>"
                f"<td>{stage_entryfield(de_id, label, label)}</td>"
                "</tr>"
            )
        lines.append("</table>")
        lines.append("</section>")

    if selector_de_id:
        selector_label = normalize(de_by_id[selector_de_id].get("formName")) or normalize(de_by_id[selector_de_id].get("name"))
        add_section("Test Type", [selector_de_id])
    else:
        selector_label = ""

    add_section("Pre-test Questions", pre_ids, "pre")
    add_section("Post-test Questions", post_ids, "post")
    if other_ids:
        add_section("Additional Questions", other_ids)

    if selector_de_id:
        selector_input_id = f"{selector_de_id}-val"
        lines.append("<script type='text/javascript'>")
        lines.append("(function(){")
        lines.append(f"var selectorId={json.dumps(selector_input_id)};")
        lines.append("function normalizeValue(v){return (v||'').toString().trim().toLowerCase();}")
        lines.append("function currentMode(){var el=document.getElementById(selectorId); if(!el){return '';} return normalizeValue(el.value);}")
        lines.append(
            "function toggle(){var mode=currentMode();"
            "var pre=document.querySelector('[data-test-section=\"pre\"]');"
            "var post=document.querySelector('[data-test-section=\"post\"]');"
            "if(pre){pre.classList.toggle('pocus-hidden', mode.indexOf('pre') === -1);}"
            "if(post){post.classList.toggle('pocus-hidden', mode.indexOf('post') === -1);}"
            "}"
        )
        lines.append(
            "function boot(tries){var el=document.getElementById(selectorId);"
            "toggle();"
            "if(!el && tries < 20){window.setTimeout(function(){boot(tries+1);}, 500); return;}"
            "if(el){el.addEventListener('change', toggle); el.addEventListener('input', toggle);}"
            "document.addEventListener('change', function(evt){if(evt && evt.target && evt.target.id === selectorId){toggle();}});}"
        )
        lines.append("boot(0);})();")
        lines.append("</script>")

    lines.append("</div>")

    link_payload: list[dict[str, Any]] = []
    for idx, de_id in enumerate(ordered_ids, start=1):
        link_payload.append(
            {
                "dataElement": {"id": de_id},
                "sortOrder": idx,
                "compulsory": compulsory_by_id.get(de_id, False),
            }
        )

    audit = {
        "sourceExpanded": False,
        "osceExpanded": False,
        "qualitativeExpanded": False,
        "orderedCount": len(ordered_ids),
        "sourceOrderUsed": len(ordered_ids),
        "mergedTestSelectorId": selector_de_id,
        "preQuestionCount": len(pre_ids),
        "postQuestionCount": len(post_ids),
    }
    return "\n".join(lines), sorted(set(expected_ids)), link_payload, audit


def main() -> int:
    parser = argparse.ArgumentParser(description="Repair POCUS forms and dataset facility OU coverage.")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--dataset-ids", default=",".join(DEFAULT_DATASET_IDS))
    parser.add_argument("--prefix", default="POCUS")
    parser.add_argument("--preview-dir", default=str(PREVIEW_DIR))
    parser.add_argument("--source-layout-payload", default=str(SOURCE_LAYOUT_PAYLOAD))
    parser.add_argument("--curated-layouts", default=str(CURATED_LAYOUTS_PATH))
    parser.add_argument("--datasets-only", action="store_true", help="Only rebuild and (optionally) attach dataset forms; do not touch program stage forms.")
    parser.add_argument("--skip-ou", action="store_true", help="Do not add/remove dataset organisationUnits (forms only).")
    parser.add_argument(
        "--include-datasets-in-import",
        action="store_true",
        help=(
            "Include dataSets in the metadata import. WARNING: some DHIS2 instances treat missing collections as "
            "replacement, which can wipe dataSetElements/sections when omitted. Prefer leaving this off when only "
            "updating dataEntryForms HTML."
        ),
    )
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--report", default="")
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    base_url = os.getenv("QA_DHIS2_URL", config.get("base_url", "")).strip()
    username = os.getenv("QA_DHIS2_USERNAME", config.get("username", "")).strip()
    password = os.getenv("QA_DHIS2_PASSWORD", config.get("password", "")).strip()
    if not base_url or not username or not password:
        raise SystemExit("Missing DHIS2 credentials")

    api = Dhis2Api(base_url, username, password)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    report_path = Path(args.report) if args.report else Path(
        f"docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_forms_ou_repair_{stamp}.json"
    )

    dataset_ids = [normalize(x) for x in args.dataset_ids.split(",") if normalize(x)]
    source_layouts, question_map = load_source_layouts(
        Path(args.source_layout_payload),
        Path(args.preview_dir),
        Path(args.curated_layouts),
    )

    ipdcf_de_items: list[dict[str, str]] = []
    ipdcf_resp = api.get("dataElements.json?paging=false&fields=id,name&filter=name:ilike:IPDCF")
    if ipdcf_resp.status == 200 and isinstance(ipdcf_resp.payload, dict):
        for row in ipdcf_resp.payload.get("dataElements") or []:
            de_id = normalize(row.get("id"))
            if UID_RE.match(de_id):
                ipdcf_de_items.append({"id": de_id, "name": normalize(row.get("name"))})
    ipdcf_de_items = sorted(ipdcf_de_items, key=lambda row: natural_key(canonical_label_from_de_name(normalize(row.get("name")))))

    programs_resp = api.get(
        f"programs.json?paging=false&filter=name:ilike:{urllib.parse.quote(args.prefix)}"
        "&fields=id,name,organisationUnits[id,name,level,children[id]],"
        "programStages[id,name,repeatable,dataEntryForm[id,name],"
        "programStageDataElements[sortOrder,compulsory,dataElement[id,name,code,valueType,optionSet[id,name]]],"
        "programStageSections[id,name,sortOrder,dataElements[id]]]"
    )
    programs = programs_resp.payload.get("programs", []) if programs_resp.status == 200 else []

    all_ous: dict[str, dict[str, Any]] = {}
    for p in programs:
        for ou in p.get("organisationUnits") or []:
            ou_id = normalize(ou.get("id"))
            if UID_RE.match(ou_id):
                all_ous[ou_id] = ou
    levels = [ou.get("level") for ou in all_ous.values() if isinstance(ou.get("level"), int)]
    max_level = max(levels) if levels else None
    facility_ou_ids: set[str] = set()
    for ou_id, ou in all_ous.items():
        children = ou.get("children") or []
        is_leaf = len(children) == 0
        if max_level is not None and isinstance(ou.get("level"), int) and ou.get("level") == max_level:
            facility_ou_ids.add(ou_id)
            continue
        if is_leaf:
            facility_ou_ids.add(ou_id)
    if not facility_ou_ids:
        facility_ou_ids = set(all_ous.keys())

    style_html = ""
    for ds_id in dataset_ids:
        ds_resp = api.get(f"dataSets/{ds_id}.json?fields=id,dataEntryForm[id,htmlCode]")
        if ds_resp.status == 200 and isinstance(ds_resp.payload, dict):
            code = normalize(((ds_resp.payload.get("dataEntryForm") or {}).get("htmlCode")))
            if code:
                style_html = code
                break
    if not style_html:
        for p in programs:
            for st in p.get("programStages") or []:
                code = normalize(((st.get("dataEntryForm") or {}).get("htmlCode")))
                if code:
                    style_html = code
                    break
            if style_html:
                break
    css = extract_style_block(style_html)

    form_payload: list[dict[str, Any]] = []
    form_sharing_cache: dict[str, dict[str, Any]] = {}

    def fetch_form_sharing(form_id: str) -> dict[str, Any]:
        if form_id in form_sharing_cache:
            return form_sharing_cache[form_id]
        # Preserve existing form sharing; do not assume it should match dataset sharing.
        fields = (
            "id,publicAccess,externalAccess,"
            "userGroupAccesses[id,access,userGroup[id,name]],"
            "userAccesses[id,access,user[id,name]]"
        )
        resp = api.get(f"dataEntryForms/{form_id}.json?fields={urllib.parse.quote(fields)}")
        out: dict[str, Any] = {}
        if resp.status == 200 and isinstance(resp.payload, dict):
            out = {
                "publicAccess": resp.payload.get("publicAccess"),
                "externalAccess": resp.payload.get("externalAccess"),
                "userGroupAccesses": resp.payload.get("userGroupAccesses") or [],
                "userAccesses": resp.payload.get("userAccesses") or [],
            }
        form_sharing_cache[form_id] = out
        return out

    program_stages_payload: list[dict[str, Any]] = []
    data_sets_payload: list[dict[str, Any]] = []

    dataset_repair: list[dict[str, Any]] = []
    dataset_expected_ids: dict[str, list[str]] = {}

    for ds_id in dataset_ids:
        fields = (
            "id,name,shortName,periodType,publicAccess,externalAccess,"
            "userGroupAccesses[id,access,userGroup[id,name]],userAccesses[id,access,user[id,name]],"
            "dataEntryForm[id,name,htmlCode],organisationUnits[id],"
            "categoryCombo[id,name,categoryOptionCombos[id,name]],"
            "sections[id,name,dataElements[id,name]],"
            "dataSetElements[dataElement[id,name,valueType,optionSet[id,name],categoryCombo[id,name,categoryOptionCombos[id,name]]]]"
        )
        status, ds = fetch_dataset(api, ds_id, fields)
        if status != 200 or not isinstance(ds, dict):
            dataset_repair.append({"dataSetId": ds_id, "status": "fetch_error", "http": status})
            continue
        form = ds.get("dataEntryForm") or {}
        form_id = normalize(form.get("id"))
        form_name = normalize(form.get("name")) or f"POCUS - Form - {normalize(ds.get('name'))}"
        if not UID_RE.match(form_id):
            restored_id = normalize(DEFAULT_DATASET_FORM_IDS.get(ds_id))
            if UID_RE.match(restored_id):
                form_id = restored_id
                # Use a current, non-stale name derived from the live dataset name.
                form_name = f"POC - Form - {normalize(ds.get('name'))}"
            else:
                dataset_repair.append({"dataSetId": ds_id, "status": "missing_form_id"})
                continue

        # Aggregate datasets: preserve live entry language. Do not use older curated/paper layouts.
        source_layout = None
        is_curated_layout = False
        ds_de_items = []
        for row in ds.get("dataSetElements") or []:
            de = row.get("dataElement") or {}
            de_id = normalize(de.get("id"))
            if UID_RE.match(de_id):
                ds_de_items.append({"id": de_id, "name": normalize(de.get("name"))})
        ds_ids = [normalize(x.get("id")) for x in ds_de_items if UID_RE.match(normalize(x.get("id")))]
        # No curated/paper layout for datasets; rely on live sections and metadata names.

        # Ensure any datasetElements missing from live sections still render somewhere sensible.
        # USLB: keep planned/emergent totals under the "Cesareans..." section when sections omit them.
        if ds_id == "kiRLtIkWxiT":
            by_name = {normalize(s.get("name")): s for s in (ds.get("sections") or []) if isinstance(s, dict)}
            target = by_name.get("Cesareans due to an ultrasound finding")
            if isinstance(target, dict):
                present = {normalize(de.get("id")) for de in (target.get("dataElements") or []) if isinstance(de, dict)}
                for row in ds.get("dataSetElements") or []:
                    de = row.get("dataElement") or {}
                    de_id = normalize(de.get("id"))
                    de_name = normalize(de.get("name"))
                    if de_id and de_id not in present and ("Planned cesareans" in de_name or "Emergent cesareans" in de_name):
                        target.setdefault("dataElements", []).append({"id": de_id, "name": de_name})

        html_code, expected_ids = build_dataset_form_html(ds, css, {}, source_layout)
        dataset_expected_ids[form_id] = expected_ids
        form_obj: dict[str, Any] = {"id": form_id, "name": form_name, "htmlCode": html_code}
        form_obj.update(fetch_form_sharing(form_id))
        form_payload.append(form_obj)

        # Only include datasets in metadata import when explicitly requested. Omitting collections on some instances
        # can wipe dataset structure (dataSetElements/sections), which is a hard regression for aggregate entry.
        if args.include_datasets_in_import:
            data_sets_payload.append(
                {
                    "id": ds_id,
                    "name": normalize(ds.get("name")),
                    "shortName": normalize(ds.get("shortName")) or normalize(ds.get("name")),
                    "periodType": normalize(ds.get("periodType")),
                    "dataEntryForm": {"id": form_id},
                    "publicAccess": ds.get("publicAccess"),
                    "externalAccess": ds.get("externalAccess"),
                    "userGroupAccesses": ds.get("userGroupAccesses") or [],
                    "userAccesses": ds.get("userAccesses") or [],
                }
            )

        current_ous = {
            normalize(ou.get("id"))
            for ou in (ds.get("organisationUnits") or [])
            if UID_RE.match(normalize(ou.get("id")))
        }
        add_ous = sorted(facility_ou_ids - current_ous)
        del_ous = sorted(current_ous - facility_ou_ids)

        dataset_repair.append(
            {
                "dataSetId": ds_id,
                "dataSetName": normalize(ds.get("name")),
                "formId": form_id,
                "expectedCells": len(expected_ids),
                "sourceLayoutUsed": bool(source_layout),
                "curatedLayoutUsed": bool((source_layout or {}).get("curated")),
                "paperLayoutUsed": bool((source_layout or {}).get("paperDerived")),
                "paperMatchRatio": (source_layout or {}).get("paperMatchRatio"),
                "currentOuCount": len(current_ous),
                "targetFacilityOuCount": len(facility_ou_ids),
                "toAddCount": len(add_ous),
                "toDeleteCount": len(del_ous),
                "status": "prepared",
            }
        )

    tracker_program_id = normalize((config.get("program_uids") or {}).get("tracker"))

    stage_repair: list[dict[str, Any]] = []
    stage_expected_ids: dict[str, list[str]] = {}

    if not args.datasets_only:
        for program in programs:
            program_id = normalize(program.get("id"))
            program_name = normalize(program.get("name"))
            for stage in program.get("programStages") or []:
                stage_id = normalize(stage.get("id"))
                stage_name = normalize(stage.get("name"))
                form = stage.get("dataEntryForm") or {}
                form_id = normalize(form.get("id"))
                form_name = normalize(form.get("name")) or f"POCUS - Form - {stage_name}"
                if not UID_RE.match(stage_id):
                    continue
                if not UID_RE.match(form_id):
                    stage_repair.append({"stageId": stage_id, "stageName": stage_name, "status": "missing_form_id"})
                    continue

                stage["_programId"] = program_id
                source_layout = source_layouts.get(form_id)
                is_curated_layout = bool((source_layout or {}).get("curated"))
                link_items = sorted(
                    [x for x in (stage.get("programStageDataElements") or []) if isinstance(x, dict)],
                    key=lambda row: row.get("sortOrder") if isinstance(row.get("sortOrder"), int) else 10**6,
                )
                stage_de_items = []
                for row in link_items:
                    de = row.get("dataElement") or {}
                    de_id = normalize(de.get("id"))
                    if UID_RE.match(de_id):
                        stage_de_items.append({"id": de_id, "name": normalize(de.get("name"))})

                stage_lower = stage_name.lower()
                if is_curated_layout:
                    pass
                elif stage_id == MERGED_TEST_STAGE_ID:
                    source_layout = None
                elif "individual patient data collection form" in stage_lower and stage_de_items:
                    base_order = [normalize(row.get("id")) for row in stage_de_items if UID_RE.match(normalize(row.get("id")))]
                    paper_layout = build_paper_layout(
                        stage_name,
                        stage_de_items,
                        base_order,
                        fallback_labels=dict((source_layout or {}).get("labelById") or {}),
                        min_match_ratio=0.30,
                        min_score=0.22,
                    )
                    if paper_layout:
                        source_layout = paper_layout
                    else:
                        source_layout = build_numeric_layout(stage_de_items, section_name="Chart Abstraction")
                else:
                    stage_ids = [normalize(x.get("id")) for x in stage_de_items if UID_RE.match(normalize(x.get("id")))]
                    base_order = [de_id for de_id in (source_layout or {}).get("order", []) if de_id in stage_ids]
                    base_order.extend([de_id for de_id in stage_ids if de_id not in base_order])
                    paper_layout = build_paper_layout(
                        stage_name,
                        stage_de_items,
                        base_order,
                        fallback_labels=dict((source_layout or {}).get("labelById") or {}),
                        min_match_ratio=0.35,
                        min_score=0.26,
                    )
                    if paper_layout:
                        source_layout = paper_layout
                    elif not source_layout:
                        source_layout = build_numeric_layout(stage_de_items, section_name="Data Entry")

                if stage_id == MERGED_TEST_STAGE_ID:
                    html_code, expected_ids, link_payload, audit = build_merged_test_stage_form_html(stage, css)
                else:
                    html_code, expected_ids, link_payload, audit = build_stage_form_html(
                        stage, css, question_map, source_layout, tracker_program_id
                    )

                stage_expected_ids[form_id] = expected_ids
                form_obj: dict[str, Any] = {"id": form_id, "name": form_name, "htmlCode": html_code}
                form_obj.update(fetch_form_sharing(form_id))
                form_payload.append(form_obj)

                program_stages_payload.append(
                    {
                        "id": stage_id,
                        "name": stage_name,
                        "program": {"id": program_id},
                        "repeatable": bool(stage.get("repeatable")),
                        "dataEntryForm": {"id": form_id},
                        "programStageDataElements": link_payload,
                    }
                )

                stage_repair.append(
                    {
                        "programId": program_id,
                        "programName": program_name,
                        "stageId": stage_id,
                        "stageName": stage_name,
                        "formId": form_id,
                        "expectedFields": len(expected_ids),
                        "sourceLayoutUsed": bool(source_layout),
                        "curatedLayoutUsed": bool((source_layout or {}).get("curated")),
                        "paperLayoutUsed": bool((source_layout or {}).get("paperDerived")),
                        "paperMatchRatio": (source_layout or {}).get("paperMatchRatio"),
                        "osceExpanded": bool(audit.get("osceExpanded")),
                        "sourceExpanded": bool(audit.get("sourceExpanded")),
                        "status": "prepared",
                    }
                )

    import_payload: dict[str, Any] = {
        "dataEntryForms": form_payload,
        "programStages": program_stages_payload,
    }
    if args.include_datasets_in_import and data_sets_payload:
        import_payload["dataSets"] = data_sets_payload

    dry_resp = api.post("metadata?importStrategy=CREATE_AND_UPDATE&atomicMode=ALL&dryRun=true", import_payload)
    apply_resp = ApiResponse(0, {"status": "skipped"})
    if args.apply and dry_resp.status == 200:
        apply_resp = api.post("metadata?importStrategy=CREATE_AND_UPDATE&atomicMode=ALL&dryRun=false", import_payload)

    ou_ops: list[dict[str, Any]] = []
    if args.apply and not args.skip_ou:
        for row in dataset_repair:
            if row.get("status") != "prepared":
                continue
            ds_id = row["dataSetId"]
            ds_resp = api.get(f"dataSets/{ds_id}.json?fields=id,organisationUnits[id]")
            current_ous = set()
            if ds_resp.status == 200 and isinstance(ds_resp.payload, dict):
                current_ous = {
                    normalize(ou.get("id"))
                    for ou in (ds_resp.payload.get("organisationUnits") or [])
                    if UID_RE.match(normalize(ou.get("id")))
                }
            for ou_id in sorted(facility_ou_ids - current_ous):
                resp = api.post(f"dataSets/{ds_id}/organisationUnits/{ou_id}", {})
                ou_ops.append({"op": "add", "dataSetId": ds_id, "orgUnitId": ou_id, "http": resp.status})
            for ou_id in sorted(current_ous - facility_ou_ids):
                resp = api.delete(f"dataSets/{ds_id}/organisationUnits/{ou_id}")
                ou_ops.append({"op": "delete", "dataSetId": ds_id, "orgUnitId": ou_id, "http": resp.status})

    dataset_verify: list[dict[str, Any]] = []
    for row in dataset_repair:
        if row.get("status") != "prepared":
            continue
        ds_id = row["dataSetId"]
        form_id = row["formId"]
        expected = set(dataset_expected_ids.get(form_id, []))

        if not args.apply:
            dataset_verify.append(
                {
                    "dataSetId": ds_id,
                    "formId": form_id,
                    "expectedCells": len(expected),
                    "renderedCells": 0,
                    "missingCells": len(expected),
                    "ouCountAfter": None,
                    "targetFacilityOuCount": len(facility_ou_ids),
                    "status": "pending_apply",
                }
            )
            continue

        form_resp = api.get(f"dataEntryForms/{form_id}.json?fields=id,htmlCode")
        rendered = set()
        if form_resp.status == 200 and isinstance(form_resp.payload, dict):
            code = normalize(form_resp.payload.get("htmlCode"))
            rendered = {f"{de}-{coc}-val" for de, coc in INPUT_DATASET_RE.findall(code)}

        ds_resp = api.get(f"dataSets/{ds_id}.json?fields=id,organisationUnits[id]")
        ou_count = 0
        if ds_resp.status == 200 and isinstance(ds_resp.payload, dict):
            ou_count = len(ds_resp.payload.get("organisationUnits") or [])

        dataset_verify.append(
            {
                "dataSetId": ds_id,
                "formId": form_id,
                "expectedCells": len(expected),
                "renderedCells": len(rendered),
                "missingCells": len(expected - rendered),
                "ouCountAfter": ou_count,
                "targetFacilityOuCount": len(facility_ou_ids),
                "status": "ok" if expected == rendered and ou_count == len(facility_ou_ids) else "mismatch",
            }
        )

    stage_verify: list[dict[str, Any]] = []
    for row in stage_repair:
        if row.get("status") != "prepared":
            continue
        stage_id = row["stageId"]
        form_id = row["formId"]
        expected = set(stage_expected_ids.get(form_id, []))

        form_resp = api.get(f"dataEntryForms/{form_id}.json?fields=id,htmlCode")
        rendered_ids = set()
        if form_resp.status == 200 and isinstance(form_resp.payload, dict):
            code = normalize(form_resp.payload.get("htmlCode"))
            rendered_ids = {f"{de}-val" for de in INPUT_STAGE_RE.findall(code)}

        stage_resp = api.get(f"programStages/{stage_id}.json?fields=id,programStageDataElements[sortOrder,dataElement[id]]")
        linked_ids = []
        if stage_resp.status == 200 and isinstance(stage_resp.payload, dict):
            linked_ids = [
                normalize((x.get("dataElement") or {}).get("id"))
                for x in sorted(stage_resp.payload.get("programStageDataElements") or [], key=lambda y: y.get("sortOrder") if isinstance(y.get("sortOrder"), int) else 10**6)
                if UID_RE.match(normalize((x.get("dataElement") or {}).get("id")))
            ]

        stage_verify.append(
            {
                "stageId": stage_id,
                "formId": form_id,
                "expectedFields": len(expected),
                "renderedFields": len(rendered_ids),
                "missingFields": len(expected - rendered_ids),
                "linkedFieldCount": len(linked_ids),
                "status": "ok" if expected == rendered_ids else "mismatch",
            }
        )

    blockers = 0
    if dry_resp.status != 200:
        blockers += 1
    if args.apply:
        blockers += sum(1 for r in dataset_verify if r.get("status") != "ok")
        blockers += sum(1 for r in stage_verify if r.get("status") != "ok")
        blockers += sum(1 for op in ou_ops if op.get("http") not in {200, 201, 204})

    report = {
        "timestamp_utc": stamp,
        "instance": api.base,
        "mode": "apply" if args.apply else "dry_run_only",
        "summary": {
            "programsChecked": len(programs),
            "facilityOuCount": len(facility_ou_ids),
            "sourceLayoutsLoaded": len(source_layouts),
            "questionMapSize": len(question_map),
            "formsPrepared": len(form_payload),
            "programStagesPrepared": len(program_stages_payload),
            "datasetsPrepared": len([r for r in dataset_repair if r.get("status") == "prepared"]),
            "stagesPrepared": len([r for r in stage_repair if r.get("status") == "prepared"]),
            "dryRunHttp": dry_resp.status,
            "applyHttp": apply_resp.status,
            "ouOps": len(ou_ops),
            "blockers": blockers,
        },
        "sourceLayoutPayload": str(Path(args.source_layout_payload)),
        "datasetRepair": dataset_repair,
        "stageRepair": stage_repair,
        "dryRun": {"http": dry_resp.status, "response": dry_resp.payload},
        "apply": {"http": apply_resp.status, "response": apply_resp.payload},
        "ouOps": ou_ops,
        "datasetVerify": dataset_verify,
        "stageVerify": stage_verify,
    }

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Wrote report: {report_path}")
    print(
        f"Summary: forms={report['summary']['formsPrepared']}, "
        f"programStages={report['summary']['programStagesPrepared']}, "
        f"facilityOu={report['summary']['facilityOuCount']}, "
        f"dryRun={report['summary']['dryRunHttp']}, apply={report['summary']['applyHttp']}, "
        f"ouOps={report['summary']['ouOps']}, blockers={report['summary']['blockers']}"
    )

    return 0 if blockers == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
    def marker(de_id: str) -> str:
        return f"[{de_id}]"
