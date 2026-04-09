# POCUS Live Instance Source of Truth

Date: 2026-03-11  
Instance: `https://dev-dhis2.seedglobalhealth.org`

This note supersedes older local assumptions where they conflict with the live QA instance.

## Current live state

- POCUS programs: `7`
- POCUS datasets: `2`
- Distinct dependent data elements across live POCUS programs and datasets: `232`
- Dependent option sets in active use: `25`
- Live POCUS indicators: `1`
- Live POCUS dashboards: `0`
- Live POCUS visualizations/event charts/event reports/legend sets: `0`
- Live program rule variables: `15`
- Live program rules: `15`

## Programs and stages

- `POCUS - Course Assessment`:
  - `IbTUtwOtAv9`
  - `12` DEs
  - custom form attached
  - `0` stage sections
- `POCUS - Individual Patient Data Collection Form`:
  - `tT75nSXNpoz`
  - `62` DEs
  - custom form attached
  - `0` stage sections
- `POCUS - Qualitative Midwife Survey`:
  - `W59n2jjtC96`
  - `2` DEs
  - custom form attached
  - `0` stage sections
- `POCUS - Qualitative Patient Survey`:
  - `rEEiNX9vsPu`
  - `6` DEs
  - custom form attached
  - `0` stage sections
- `POCUS - Quantitative Midwife Survey`:
  - `x1b6OtRwhHp`
  - `44` DEs
  - custom form attached
  - `0` stage sections
- `POCUS - Quantitative Patient Survey`:
  - `u8uTN2UL2cC`
  - `52` DEs
  - custom form attached
  - `0` stage sections
- `POCUS Trainee Progress Tracker`:
  - `PKSwRZ8G4B6` `POCUS - Test` with `21` DEs
  - `ZqHWdbIE9f5` `POCUS - OSCE Evaluation` with `13` DEs
  - both have custom forms attached
  - `0` stage sections

## Datasets

- `cvbuXhPaoXv` `POCUS - Maternity Ward Logbook`
  - `6` DEs
  - `3` dataset sections
  - `formType=CUSTOM`
- `kiRLtIkWxiT` `POCUS - Ultrasound Logbook`
  - `14` DEs
  - `4` dataset sections
  - `formType=CUSTOM`

## Analytics state

- Only one live POCUS indicator exists:
  - `spXdNlPsgyY`
  - `Pr_228 Percent of patients who needed an ultrasound during rounds that received it at the bedside with POCUS`
- No live POCUS dashboards exist yet.
- No live POCUS visualization, event chart, event report, or legend set objects exist yet.

## Rule state

- `POCUS - Individual Patient Data Collection Form`: `7` rules, `7` variables
- `POCUS - Quantitative Patient Survey`: `7` rules, `7` variables
- `POCUS - Quantitative Midwife Survey`: `1` rule, `1` variable
- Other POCUS programs: `0` rules

## Dependency notes

- Live custom forms are carrying most presentation structure.
- `programStageSections` are not currently the live source of UI grouping for the POCUS programs.
- Some live DEs linked into POCUS, especially OSCE rubric DEs, are not POCUS-prefixed by name. This is valid on the instance and should not be treated as a broken link.
- Older QA assumptions that infer completeness only from `name:ilike:POCUS` are stale.

## Files created from this pass

- JSON snapshot:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/live_instance_context_2026-03-11.json`
- Runtime QA outputs:
  - `qa_post_import_summary_live.json`
  - `qa_post_import_details_live.json`
  - `qa_post_import_details_live.csv`

## Implication for next work

- Indicators should now be designed from the live DE graph, not from older CSV counts.
- Dashboards will be net-new metadata work because no POCUS dashboard layer currently exists live.
- Documentation should describe custom-form behavior as it exists on-instance, not the older section-based design language.
