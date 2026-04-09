# POCUS DHIS2 Metadata Handoff

Date: March 13, 2026  
Workspace: `/Users/sean/Documents/GitHub/dhis2Sync`  
Live QA source of truth: `https://dev-dhis2.seedglobalhealth.org`

## Objective

This document is the current handoff for POCUS rules, indicators, and custom-form work on the live QA DHIS2 instance. It replaces the earlier pure-spec view with a live-state summary so the next session can continue without re-auditing the instance.

## Canonical Product Decisions

- The live QA instance is the source of truth for implemented metadata.
- Tracker structure is canonical as currently deployed:
  - registration and demographics are handled through tracked entity attributes
  - one merged test stage uses a selector DE to show either pre-test or post-test questions
  - OSCE remains a separate stage
- Quantitative survey forms should follow the paper tools closely and avoid exposing technical metadata labels.
- OSCE feedback should be captured in section-level comments plus final comments, not one comment box per scored row.

## Current Live Status

### Tracker Program

- Program: `POC Trainee Progress Tracker`
- Live stages:
  - merged test stage `PKSwRZ8G4B6`
  - OSCE stage `ZqHWdbIE9f5`
- Live tracker rules:
  - selector-driven hide pre-test block
  - selector-driven hide post-test block
- Live tracker rule variables:
  - `PRV_TEST_TYPE`
- Live tracker program indicators: `10`
  - pre-test submissions
  - post-test submissions
  - pre-test mean score
  - pre-test score percentage
  - post-test mean score
  - post-test score percentage
  - OSCE evaluation count
  - OSCE mean score
  - OSCE score percentage
  - OSCE pass rate
- All tracker program indicators now have `displayInForm = true`.
- All `10` tracker program indicators now read back with intact indicator definitions after the March 13, 2026 repair:
  - `code` present
  - `expression` present
  - `aggregationType` present
  - `filter` present where applicable

### Tracker Test Form

- Data entry form id: `FzoZ9yWlDNk`
- Current state:
  - paper-style prompt wording
  - custom radio answer widgets bound to hidden DHIS2 entry fields
  - selector-driven pre/post visibility
  - embedded reference images removed
  - technical labels and seed placeholders removed
  - live form payload was re-applied on March 13, 2026 to force the image-free HTML back onto the instance
- Current analytics note:
  - side-by-side pre-test and post-test scoring is live through the tracker indicator set
  - direct improvement analytics are now modeled through score-summary TEAs and enrollment-level program indicators
  - current improvement tiles remain blank until usable completed pre/post test submissions exist on the live instance

### Tracker OSCE Form

- Data entry form id: `yQkP5ABjk4U`
- Current state:
  - rubric sections mirror the paper tool
  - custom score columns for `Mastered`, `Proficient`, and `Unsatisfactory`
  - section comment capture is live
  - final comments capture is live
  - the stage-to-form link was reattached on March 13, 2026 so the OSCE stage again reads back with form `yQkP5ABjk4U`
- OSCE comment data elements now live in stage `ZqHWdbIE9f5`:
  - `NzLOtXN4CEu` image optimization comments
  - `tQOIrxA8nzY` overview scan/fetal number comments
  - `drAouJzreGf` fetal presentation comments
  - `vF7knzHkPkU` fetal heart rate comments
  - `XaP4A2UDbUy` placental location comments
  - `XQCBLscgLzj` amniotic fluid assessment comments
  - `hpQc8tCsx6Z` final comments

### IPDCF

- Program rules live: `11`
- Program rule variables live: `11`
- Program indicators live: `11`
- Known newly added indicators:
  - `ZmW3f6SGCHD` mean prenatal visits
  - `Ru3K1c0pj8J` mean previous pregnancies
  - `qcdwtUfzDDW` mean previous cesareans
  - `EpTfHeelQ29` records with pregnancy-related ultrasound received
  - `onYCCUJGqZk` records with gestational diabetes in most recent pregnancy
  - `RZUNH5eoh5J` records with placenta previa in most recent pregnancy
  - `AoWAitAsA2F` planned cesarean deliveries among reviewed records
  - `ZLtQr6b4anV` emergent cesarean deliveries among reviewed records

### Quantitative Surveys

- Quantitative Midwife Survey
  - program rules live: `1`
  - program rule variables live: `1`
  - program indicators live: `4`
- Quantitative Patient Survey
  - program rules live: `7`
  - program rule variables live: `7`
  - program indicators live: `6`
- Both quantitative forms were rebuilt to match the paper tools more closely:
  - stage-scoped entryfield tokens fixed
  - option layout improved
  - technical checkbox labels removed
  - long-text seed placeholders removed
  - fake numbering removed

### Broader Indicator Status

- Earlier indicator build state on March 11, 2026:
  - classic indicators in scope: `15`
  - safe program indicators in scope: `15`
- Tracker indicator additions on March 12, 2026 extended tracker coverage beyond that earlier snapshot.

## What Changed In The March 12, 2026 Session

### Tracker Forms

- Rebuilt the merged test form from generator logic in `rebuild_tracker_forms.py`.
- Rebuilt the OSCE form from generator logic in `rebuild_tracker_forms.py`.
- Removed hidden technical seed text from tracker forms.
- Removed the residual bad `3037 weeks` wording from the visible test form.
- Removed embedded reference images from the tracker test form.

### Tracker Indicators

- Added five new tracker indicators through `poc_create_tracker_indicators.py`:
  - `XsoTnbV7ZkL` `POC - Tracker - Pre-test mean score`
  - `EzVaz4JrMTd` `POC - Tracker - Pre-test score percentage`
  - `w7E0US5SSBM` `POC - Tracker - Post-test mean score`
  - `Faepk24k5oz` `POC - Tracker - Post-test score percentage`
  - `qxinQdimDYM` `POC - Tracker - OSCE pass rate`

### OSCE Comments

- Added `7` live `LONG_TEXT` data elements for OSCE comments.
- Added those data elements into the OSCE stage in section-aligned order.
- Rebuilt the live OSCE form so comments are captured in a way that matches the paper tool’s intent without overloading the assessor.

### Capture Indicator Behavior

- Confirmed all tracker program indicators now have `displayInForm = true`.
- Confirmed the QA instance has no custom `capture` datastore layout overrides.
- Practical implication:
  - tracker indicators are configured on the metadata side to surface through Capture’s indicator widget path
  - this has not been fully proven by browser QA in this document; Capture-side visual confirmation is still needed

## What Changed In The March 13, 2026 Repair

### Tracker Repair Scope

- Captured fresh live backups for:
  - tracker test form
  - tracker OSCE form
  - tracker test stage
  - tracker OSCE stage
  - tracker program indicators
- Re-applied the live tracker test form `FzoZ9yWlDNk`.
- Re-applied the live OSCE form `yQkP5ABjk4U`.
- Reattached OSCE stage `ZqHWdbIE9f5` to the OSCE custom form.
- Restored all `10` tracker program indicators from the known-good pre-display backup so their definitions were preserved while keeping `displayInForm = true`.

### Verified Live Readback After Repair

- Test form `FzoZ9yWlDNk`:
  - `0` `<img>` tags in the live form payload
  - live form timestamp updated on March 13, 2026
- OSCE form `yQkP5ABjk4U`:
  - comment labels present in the live HTML
  - `<textarea>` elements present in the live HTML
- OSCE stage `ZqHWdbIE9f5`:
  - now reads back with `dataEntryForm.id = yQkP5ABjk4U`
  - comment DE count in stage readback: `7`
- Tracker program indicators:
  - count: `10`
  - `displayInForm = true` on all `10`
  - `code` present on all `10`
  - `expression` present on all `10`

### Root Cause Logged

- The prior tracker indicator display update path used an unsafe partial metadata update.
- That update preserved `displayInForm` but did not preserve the full indicator body reliably on live readback.
- The repair restored the full indicator bodies from backup and patched the local script to preserve critical fields going forward.

## What Changed In The March 13, 2026 Dashboard And Improvement Build

### Dashboard Build

- Created `4` private dashboards for the current user:
  - `POC - Training Outcomes`
  - `POC - Clinical Record Review`
  - `POC - Survey Findings`
  - `POC - Facility Logbook Review`
- Created supporting analytics objects:
  - `31` private event charts
  - `8` private visualizations
- Verified private sharing after build through final readback.
- Important implementation note:
  - the QA instance did not honor metadata `dryRun=true`
  - accidental pilot objects were cleaned up
  - the local dashboard build path now treats metadata dry-run as unsafe on this instance

### Tracker Pre/Post Improvement Model

- Added `3` tracker score-summary tracked entity attributes:
  - `XJ7RuUs91Yv` latest pre-test total score
  - `EiJnfy2MVgm` latest post-test total score
  - `igcOAbsY6fU` score improvement
- Added `2` enrollment-level tracker program indicators:
  - `crSVZpdh1RL` mean score improvement
  - `qxluYp4cZ7Z` trainees with score improvement
- Added `2` improvement visualizations to `POC - Training Outcomes`:
  - `OK7Oc8zflvl` mean score improvement
  - `tRU1stBoC77` trainees with score improvement
- The sync path ran successfully, but current live tracker test data did not include usable completed responses for backfill:
  - `1` scheduled empty event found
  - `0` completed test events with data values available for score-summary sync

## Key Artifacts

### Tracker

- Indicator create result:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_program_indicator_create_2026-03-12T12-24-33Z.json`
- Indicator accountability:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_indicator_accountability_2026-03-12T12-25-07Z.json`
- OSCE comments + indicator display result:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_osce_comments_and_indicator_display_result_2026-03-12T12-43-49Z.json`
- OSCE comments + indicator display accountability:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_osce_comments_indicator_display_accountability_2026-03-12T12-45-28Z.json`
- Tracker image-removal accountability:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_form_image_removal_accountability_2026-03-12T12-52-11Z.json`
- Latest tracker form rebuild result:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_form_rebuild_result_2026-03-12T12-51-35Z.json`
- Final-leg repair accountability:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_final_leg_repair_accountability_2026-03-13T08-50-49Z.json`
- Fresh pre-repair backups from March 13, 2026:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_test_form_backup_pre_final_fix_2026-03-13T08-48-50Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_osce_form_backup_pre_final_fix_2026-03-13T08-48-50Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_testStage_backup_pre_final_fix_2026-03-13T08-48-50Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_osceStage_backup_pre_final_fix_2026-03-13T08-48-50Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_programIndicators_backup_pre_final_fix_2026-03-13T08-48-50Z.json`

### Quantitative Surveys

- Quantitative widget rebuild results:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/quantitative_widget_rebuild_result_2026-03-12T09-54-48Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/quantitative_widget_rebuild_result_2026-03-12T11-10-36Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/quantitative_widget_rebuild_result_2026-03-12T11-17-24Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/quantitative_widget_rebuild_result_2026-03-12T11-34-26Z.json`
- Quantitative accountability artifacts:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/quantitative_layout_accountability_2026-03-12T09-55-29Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/quantitative_checkbox_cleanup_accountability_2026-03-12T11-11-10Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/quantitative_longtext_cleanup_accountability_2026-03-12T11-17-53Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/quantitative_numbering_cleanup_accountability_2026-03-12T11-34-58Z.json`

### Earlier Reference Artifacts

- Live indicator audit from March 11, 2026:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/poc_live_indicator_audit_2026-03-11T13-53-36Z.md`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/poc_live_indicator_audit_2026-03-11T13-53-36Z.json`
- Earlier program indicator batch:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/poc_safe_program_indicator_create_2026-03-11T13-53-16Z.json`
- Earlier classic indicator batch:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/poc_classic_indicator_create_2026-03-11T13-47-00Z.json`

### Dashboards And Improvement Model

- Dashboard final readback:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_dashboard_final_readback_2026-03-13T12-03-00Z.json`
- Dashboard build backups:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_dashboard_build_backup_dashboards_2026-03-13T11-50-59Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_dashboard_build_backup_visualizations_2026-03-13T11-50-59Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_dashboard_build_backup_eventCharts_2026-03-13T11-50-59Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_dashboard_build_backup_eventReports_2026-03-13T11-50-59Z.json`
- Dashboard pilot cleanup and sharing fix:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_dashboard_pilot_cleanup_backup_2026-03-13T11-57-51Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_dashboard_sharing_fix_2026-03-13T12-02-00Z.json`
- Rename assessment inventory:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_to_poc_rename_inventory_2026-03-13T12-10-00Z.json`
- Tracker pre/post model backups and readback:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_prepost_model_backup_2026-03-13T12-41-00Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_prepost_model_sync_2026-03-13T12-41-00Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_prepost_model_readback_2026-03-13T12-41-00Z.json`
- Rename execution artifacts:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_to_poc_live_backup_2026-03-13T20-52-30Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_to_poc_live_finish_2026-03-13T21-02-40Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_to_poc_extra_viz_readback_2026-03-13T21-03-32Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_to_poc_live_accountability_2026-03-13T21-04-25Z.json`
- Remaining visible-text cleanup artifacts:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/remaining_pocus_text_backup_2026-03-13T21-08-26Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/remaining_pocus_text_readback_2026-03-13T21-08-26Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/remaining_pocus_text_accountability_2026-03-13T21-08-26Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/quantitative_widget_rebuild_result_2026-03-13T21-11-30Z.json`

## Open Gaps And Risks

### Tracker

- The tracker now has a clean live improvement model based on score-summary TEAs and enrollment-level indicators.
- Current risk is operational, not structural:
  - the live tracker test dataset currently has insufficient completed response data to populate the new improvement tiles
  - the sync script must be rerun after real pre-test and post-test submissions land
- Capture UI still needs direct browser confirmation that indicator widgets appear as expected during data entry, even though the metadata now reads back correctly after repair.

### Qualitative Programs

- Qualitative tools still do not appear to have the coded sentiment/theme structure needed for the original spec’s full indicator ambitions.

### Quantitative Programs

- Quantitative survey UI is materially improved, but final browser QA is still the real acceptance test.
- Mean-score style analytics remain constrained by how the Likert values are currently coded.

### Aggregate Logbooks

- Some denominator gaps remain for the original maternity and ultrasound aggregate indicator ambitions.

### Dashboards

- Dashboard metadata is live but currently private to the implementation user only.
- Browser validation is still needed for the final dashboard layout and interpretation flow.
- Any broad sharing change should be treated as a separate controlled update because sharing wipe risk is real on this instance.

### Naming

- The visible `POCUS` to `POC` rename pass is complete for live programs, datasets, dashboards, visualizations, event charts, form names, stage names, and targeted data-element naming fields.
- Remaining live uses of the string `POCUS` in the targeted survey metadata were cleaned up on March 13, 2026 through:
  - targeted data-element label updates
  - one program-indicator title update
  - one event-chart title update
  - quantitative custom-form HTML reapplication for the patient and midwife surveys
- Remaining `POCUS` strings in the live quantitative form payloads are now limited to backend option codes and hidden values, not visible prompts.

## Recommended Next Actions

1. Perform direct browser QA in Capture for:
   - tracker test form
   - tracker OSCE form
   - tracker indicator visibility during capture
   - specifically confirm the March 13, 2026 tracker repair resolved:
     - stale reference-image rendering in the test stage
     - OSCE comment visibility
     - tracker indicator visibility
2. Validate the new training dashboard improvement tiles after real tracker pre-test and post-test data exists, then rerun `enhance_tracker_pre_post_model.py --apply` if needed to refresh score-summary attributes.
3. Reconcile the remaining original spec against the live QA design and mark each item as:
   - live
   - partial
   - missing
   - superseded
4. Keep scripts and docs aligned with the executed `POCUS` to `POC` live rename so future rebuilds do not recreate stale visible names.

Operational checklist for these items:

- `docs/live-status-checklist.md`

## Validation Snapshot

- `python3 -m py_compile rebuild_tracker_forms.py`
- `python3 rebuild_tracker_forms.py`
- `python3 -m py_compile poc_create_tracker_indicators.py`
- `python3 poc_create_tracker_indicators.py`
- `python3 -m py_compile patch_tracker_osce_comments_and_indicator_display.py`
- `python3 patch_tracker_osce_comments_and_indicator_display.py`
- `python3 -m py_compile build_pocus_dashboards.py`
- `python3 build_pocus_dashboards.py`
- `python3 -m py_compile enhance_tracker_pre_post_model.py`
- `python3 enhance_tracker_pre_post_model.py --apply`

## Repo Files To Start With Next Session

- `rebuild_tracker_forms.py`
- `poc_create_tracker_indicators.py`
- `patch_tracker_osce_comments_and_indicator_display.py`
- `build_pocus_dashboards.py`
- `enhance_tracker_pre_post_model.py`
- `docs/seed-pocus-program-rules-indicators.md`

## Suggested First Command Next Session

- `sed -n '1,240p' docs/seed-pocus-program-rules-indicators.md`
