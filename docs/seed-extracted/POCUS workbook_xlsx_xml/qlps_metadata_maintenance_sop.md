# QLPS Metadata Maintenance SOP

Date: 2026-03-11
Tool: Qualitative Patient Survey
Scope: form presentation, stage linkage, data element labels, and safe metadata maintenance for the qualitative patient tool only.

## Live object map

- Program: `UbTzr1GOEvp` `POCUS - Qualitative Patient Survey`
- Stage: `rEEiNX9vsPu` `POCUS - Qualitative Patient Survey`
- Data entry form: `v2bOOZ2WfiL` `POCUS - Form - POCUS - Qualitative Patient Survey`
- Data elements:
  - `SPPllZS2AqH` `POC - QLPS - 1. First Ultrasound?`
  - `V3R4D4CeSgM` `POC - QLPS - 1. i) Scan comparison`
  - `wVrUTg4Xll9` `POC - QLPS - 1. i) a) Scan comparison`
  - `tpgWsxWsQ6l` `POC - QLPS - 1. i) b) Scan preference`
  - `ILOhYICcIBH` `POC - QLPS - 1. i) b) Scan preference narrative`
  - `uD1qEUDuxUJ` `POC - QLPS - 2. POCUS Experience`

## Protected surfaces

Do not change these without explicit approval:
- question wording shown to users
- form HTML/CSS
- the 2-question hierarchy of the tool
- the nesting of the comparison prompts under question `1`
- the no-scroll input treatment used as the current benchmark
- the stronger visibility treatment for nested prompt labels

## Mandatory pre-change backup

Before any live change, capture:
- `/programs/UbTzr1GOEvp`
- `/programStages/rEEiNX9vsPu`
- `/dataEntryForms/v2bOOZ2WfiL`
- the six linked data elements

Store the payload with a UTC timestamp in `docs/seed-extracted/POCUS workbook_xlsx_xml/`.

## Verification checklist

- Stage still has exactly six linked DEs.
- Sort order remains `1` through `6`.
- Only `2` top-level questions are rendered.
- Nested prompts under question `1` remain visually distinct and legible.
- The form stores six entry-field tags for the six responses.
- No horizontal table scrolling occurs.
- Form CSS still uses the benchmark: `table-layout: fixed`, `table min-width: 0`, `question column 42%`, `response column 58%`, and full-width response controls with `min-width: 0`.

## Live program-rule logic

- `PRV_QLPS_FIRST_ULTRASOUND` reads `SPPllZS2AqH` using option codes.
- `PRV_QLPS_SCAN_DIFFERENCE` reads `V3R4D4CeSgM` using option codes.
- `PRV_QLPS_SCAN_PREFERENCE` reads `tpgWsxWsQ6l` using option codes.
- Rule `rzj69I9tqJx` hides all previous-scan child prompts when question `1` is blank or `Yes`.
- Rule `qW3ROIwpTA8` hides the detailed comparison and preference prompts when the scan-difference question is blank or `No`.
- Rule `IvpmtFynMC3` hides the preference narrative when the preference question is blank or `No`.
