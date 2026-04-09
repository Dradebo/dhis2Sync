# POCUS Live Program Assessment

Date: March 23, 2026
Instance: `https://dev-dhis2.seedglobalhealth.org`
Workspace: `/Users/sean/Documents/GitHub/dhis2Sync`

## April 8, 2026 Addendum

This document remains the March 23 baseline, but the ultrasound scope has materially advanced since then.

Current ultrasound state on QA as of April 8, 2026:

- original event source remains unchanged:
  - program `Ks8KD6s1E2M`
  - stage `VnJpYVszysY`
- new separate tracker now exists:
  - program `lJj7Mehwwdg` `POC - Ultrasound Patient Tracker`
  - tracked entity type `ixhzvloogMw` `POC - Ultrasound Patient`
  - repeatable stage `dx45RwFv7CA` `Ultrasound Scan Visit`
- tracker registration/search model now uses:
  - `POCUS - Name`
  - `POC - US Patient - Gravida`
  - `POC - US Patient - Parity`
  - `POC - US Patient - Address`
  - `POCUS - Age`
  - `POC - US Patient - Composite key`
- tracker stage section grouping now mirrors the event-stage structure, excluding only patient demographics because those fields moved to TEAs:
  - `Scanner Details`
  - `Pregnancy details`
  - `Scan Details`
  - `Complications Found on Ultrasound`
  - `Management of complications identified`
  - `Other information`
  - `Comments`
- historical event data has now been ported into the tracker on QA:
  - `19` TEIs
  - `19` enrollments
  - `19` repeatable scan events

Primary April 8 references:

- `/Users/sean/Documents/GitHub/dhis2Sync/docs/pocus-ultrasound-tracker-transition-spec-2026-04-08.md`
- `/Users/sean/Documents/GitHub/dhis2Sync/docs/pocus-ultrasound-porting-assessment-2026-04-08.md`
- `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/ultrasound_tracker_port_apply_2026-04-08T11-03-57Z.json`

## Purpose

This report consolidates the current live-state assessment for the POCUS tracker and event programs that will be handled together in the next metadata customization leg.

It is based on direct live readback from the QA instance and is intended to:

- establish the live instance as source of truth
- document what currently exists and where live data already exists
- separate structural metadata issues from form-layout issues
- flag programs and stages that need careful handling because prior curated prompt-and-entry layouts are no longer clearly preserved

## Backup And Evidence

- Restore-safe backup:
  - `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/event_program_restore_safe_backup_2026-03-23T18-05-13Z.json`
- Broad live snapshot:
  - `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_live_snapshot_2026-03-23T17-52-00Z.json`
- Broad QA outputs:
  - `/Users/sean/Documents/GitHub/dhis2Sync/qa_summary.json`
  - `/Users/sean/Documents/GitHub/dhis2Sync/qa_details.json`

## Executive Summary

The live instance currently separates into three practical groups:

1. Programs whose active stage forms still appear structurally intact and likely preserve the curated "question with entry field beside it" behavior.
2. Programs with stale duplicate stages that do not preserve that curated layout.
3. Programs or stages that currently rely on non-custom rendering and need a fresh decision rather than automatic rollback assumptions.

The main confirmed structural issues are:

- duplicate stale stages on both quantitative event programs
- missing tracker stage form links on all three tracker stages

The new ultrasound event program should not be treated as a rollback/regression target by default. It is live as a section-based default-rendered event stage with one data-bearing event already present.

## Program Inventory

### Event Programs

| Program | Program ID | Stages | Rules | Rule Vars | Indicators | Live Events | Events With Values |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| POC - Course Assessment | `vIlDkm2XZ47` | 1 | 0 | 0 | 3 | 2 | 1 |
| POC - Individual Patient Data Collection Form | `sRT2req8SUi` | 1 | 11 | 11 | 11 | 1 | 1 |
| POC - Qualitative Midwife Survey | `ZAoGcrlSMJ8` | 1 | 0 | 0 | 1 | 0 | 0 |
| POC - Qualitative Patient Survey | `UbTzr1GOEvp` | 1 | 3 | 3 | 1 | 0 | 0 |
| POC - Quantitative Midwife Survey | `qd0vN0vV8G1` | 2 | 1 | 1 | 4 | 0 | 0 |
| POC - Quantitative Patient Survey | `fkKwvjpL9lL` | 2 | 7 | 7 | 6 | 0 | 0 |
| POC- UltraSound logbook | `Ks8KD6s1E2M` | 1 | 2 | 8 | 0 | 1 | 1 |

### Tracker Program

| Program | Program ID | Stages | Indicators | Live Events | Events With Values |
| --- | --- | ---: | ---: | ---: | ---: |
| POC Trainee Progress Tracker | `l2ID8Y8XC3M` | 3 | 18 | 50 | 50 |

Tracker live event distribution:

- `Course progress` `yaJ1Uy75WJH`: 27 completed events
- `POC - Test` `PKSwRZ8G4B6`: 0 live events
- `POC - OSCE Evaluation` `ZqHWdbIE9f5`: 23 completed events

## Stage-Level Findings

### Structurally Intact Active Event Stages

These stages currently have linked custom forms and their HTML still contains embedded `entryfield` tokens in row-based layouts. They are the best candidates for "curated layout preserved" on live.

- `IbTUtwOtAv9` `POC - Course Assessment`
- `tT75nSXNpoz` `POC - Individual Patient Data Collection Form`
- `W59n2jjtC96` `POC - Qualitative Midwife Survey`
- `rEEiNX9vsPu` `POC - Qualitative Patient Survey`
- `x1b6OtRwhHp` `POC - Quantitative Midwife Survey`
- `u8uTN2UL2cC` `POC - Quantitative Patient Survey`

### Confirmed Stale Or Risky Stages

These stages do not currently preserve the curated form behavior and should be handled as live-risk objects.

- `ineqolLMBO2` `POC - Quantitative Midwife Survey`
  - no linked custom form
  - same program still has active stage `x1b6OtRwhHp`
  - strong stale-duplicate signal
- `HN7mWOm3liV` `POC - Quantitative Patient Survey`
  - no linked custom form
  - same program still has active stage `u8uTN2UL2cC`
  - strong stale-duplicate signal

### Tracker Stages

The tracker stages currently read back without linked `dataEntryForm` objects on live:

- `yaJ1Uy75WJH` `Course progress`
- `PKSwRZ8G4B6` `POC - Test`
- `ZqHWdbIE9f5` `POC - OSCE Evaluation`

This diverges from the earlier March 13, 2026 tracker handoff and should be treated as current live truth.

### Ultrasound Event Stage

The ultrasound event program is fresh scope and should not be forced into the older custom-form recovery narrative.

- Program: `Ks8KD6s1E2M`
- Stage: `VnJpYVszysY`
- Current live model:
  - 1 stage
  - 26 stage data elements
  - 8 program stage sections
  - no linked `dataEntryForm`
  - 1 live event with values

Its section structure on live is:

- `Patient Demographics`
- `Scanner Details`
- `Pregnancy details`
- `Scan Details`
- `Complications Found on Ultrasound`
- `Management of complications identified`
- `Other information`
- `Comments`

Interpretation:

- this is currently a section-based default stage design
- absence of a custom form is not by itself proof of breakage
- the real decision is whether this default section-based layout is acceptable for the product intent, or whether this new program now requires a curated custom form

## Entry-Field-Next-To-Question Assessment

This assessment is about whether the current live stage appears to preserve the curated prompt-plus-entry layout, not whether the stage is merely functional.

### Likely Preserved

- `POC - Course Assessment` stage `IbTUtwOtAv9`
- `POC - Individual Patient Data Collection Form` stage `tT75nSXNpoz`
- `POC - Qualitative Midwife Survey` stage `W59n2jjtC96`
- `POC - Qualitative Patient Survey` stage `rEEiNX9vsPu`
- `POC - Quantitative Midwife Survey` stage `x1b6OtRwhHp`
- `POC - Quantitative Patient Survey` stage `u8uTN2UL2cC`

Reason:

- linked custom form exists
- row-oriented HTML markers are present
- embedded `entryfield` tokens are present

### Not Preserved

- `POC - Quantitative Midwife Survey` stage `ineqolLMBO2`
- `POC - Quantitative Patient Survey` stage `HN7mWOm3liV`
- tracker stages `yaJ1Uy75WJH`, `PKSwRZ8G4B6`, `ZqHWdbIE9f5`

Reason:

- no linked custom form on live stage

### Default Section Layout

- `POC- UltraSound logbook` stage `VnJpYVszysY`

Reason:

- new ultrasound event program uses default section-based stage rendering rather than a custom form
- this should be treated as a fresh design decision, not automatic rollback evidence

## Program-Specific Notes

### POC - Course Assessment

- live and data-bearing
- no structural issues found
- curated custom form still present

### POC - Individual Patient Data Collection Form

- live and data-bearing
- rules, rule variables, and indicators all present
- curated custom form still present

### POC - Qualitative Midwife Survey

- no live events currently
- simple form footprint
- curated custom form still present

### POC - Qualitative Patient Survey

- no live events currently
- rule layer present
- curated custom form still present

### POC - Quantitative Midwife Survey

- duplicate-stage issue is live
- active stage appears to be `x1b6OtRwhHp`
- stale unlinked stage `ineqolLMBO2` remains attached to the same program

### POC - Quantitative Patient Survey

- duplicate-stage issue is live
- active stage appears to be `u8uTN2UL2cC`
- stale unlinked stage `HN7mWOm3liV` remains attached to the same program

### POC- UltraSound logbook

- fresh scope
- live and data-bearing
- no custom form linked
- should be assessed as a product/layout decision, not yet as a metadata defect

### POC Trainee Progress Tracker

- live and heavily data-bearing
- all tracker stages currently read back without linked `dataEntryForm`
- this must be treated as a live-risk area before any tracker customization

## Recommended Handling Order

1. Freeze assumptions to current live state only. Do not use March 13 tracker form assumptions as truth.
2. Treat both quantitative duplicate-stage problems as first-tier cleanup candidates, but only after preserving full restore-safe payloads and confirming no hidden references depend on the stale stage IDs.
3. Treat tracker as high-risk because live data already exists and stage form links are currently absent.
4. Treat the ultrasound event program as fresh design scope:
   - verify whether section-based default rendering is acceptable
   - if not acceptable, explicitly design a custom form rather than framing the work as repair
5. Keep protected-surface rules in force for any future form or user-visible label/layout changes.

## Mutation Boundary

No live mutation was performed as part of this assessment.

Before any live update to forms, stage links, question ordering, visible labels, or section structure:

- capture a fresh scoped backup again at object level
- capture sharing for all mutated objects
- obtain explicit approval for protected-surface changes
- plan a direct live readback after mutation
