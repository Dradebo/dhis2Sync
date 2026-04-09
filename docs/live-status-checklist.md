# POCUS Live Status Checklist

Date: March 25, 2026  
Repo: `/Users/sean/Documents/GitHub/dhis2Sync`  
Instance: `https://dev-dhis2.seedglobalhealth.org`

## Purpose

This checklist separates remaining QA and follow-up work from the broader handoff narrative. Use it to track what still needs verification or implementation on the live QA instance.

Execution runbook:

- `docs/pocus-final-leg-qa-runbook.md`

## Current Summary

- Aggregate logbooks: structurally recovered and loading again on live
- Ultrasound tracker: separate tracker created, section-aligned, and backfilled from event-source data on QA
- Quantitative survey custom forms: rebuilt, de-duplicated at stage level, and materially improved
- Quantitative Midwife write-through: browser-proven on live
- Course Assessment: still has a save persistence defect
- IPDCF metadata: restored, pending one clean browser pass for question `9`
- Tracker forms and indicator layer: live by metadata readback, with Capture QA still open
- Tracker pre/post improvement model: live
- Dashboards: built and private to the implementation user

## Capture QA

- [ ] Verify tracker test form in Capture
  - Confirm pre-test selection shows only pre-test questions
  - Confirm post-test selection shows only post-test questions
  - Confirm answers save correctly for all 10 questions
  - Confirm no images appear in the tracker test form
  - Evidence target:
    - screenshot or note against `FzoZ9yWlDNk`

- [ ] Verify tracker OSCE form in Capture
  - Confirm all rubric rows render correctly
  - Confirm each score radio selection saves correctly
  - Confirm all 6 section comment boxes save correctly
  - Confirm final comments save correctly
  - Evidence target:
    - screenshot or note against `yQkP5ABjk4U`

- [ ] Verify tracker indicators appear in Capture
  - Confirm indicator widget is visible where expected during tracker data entry
  - Confirm at least one pre-test indicator is shown
  - Confirm at least one OSCE indicator is shown
  - Constraint:
    - API confirms `displayInForm = true`
    - browser/UI confirmation is still required

## Quantitative QA

- [ ] Verify quantitative patient survey in browser
  - Confirm all visible entry fields render
  - Confirm no technical labels appear
  - Confirm numbering/order is acceptable after the latest live cleanup
  - Confirm long-text fields start empty
  - Confirm option-set selections persist after save and reopen

- [x] Verify quantitative midwife survey in browser
  - Latest known result:
    - write-through confirmed on March 24, 2026 for live event `mxtsQEoZZlh`
    - persisted fields confirmed:
      - `z8quhHnVlH5`
      - `lUsnyJGT4nm`
  - Residual caution:
    - one broader visual polish/numbering pass may still be needed

## Event Program QA

- [ ] Verify Course Assessment in browser
  - Confirm custom Likert controls persist through save and reopen
  - Current known issue:
    - tested event `UapeBizNqIE` did not retain saved `dataValues`

- [ ] Verify IPDCF in browser after latest republish
  - Confirm question `9` yes/no persists through save
  - Confirm question `9` subordinate rows reveal and hide correctly
  - Current metadata baseline:
    - stage `tT75nSXNpoz` now reads back with `63` linked data elements

## Aggregate QA

- [ ] Run final aggregate save-and-reopen smoke test
  - Enter 1 non-dummy value in each recovered aggregate tool
  - Save and reopen
  - Confirm persistence
  - Confirm analytics/Data Visualizer can see both imported and newly entered data

## Ultrasound Tracker

- [x] Create separate ultrasound tracker program on QA
  - Program:
    - `lJj7Mehwwdg` `POC - Ultrasound Patient Tracker`
  - Tracked entity type:
    - `ixhzvloogMw` `POC - Ultrasound Patient`
  - Repeatable stage:
    - `dx45RwFv7CA` `Ultrasound Scan Visit`

- [x] Align ultrasound tracker stage sections to event-program structure
  - Confirmed tracker sections:
    - `Scanner Details`
    - `Pregnancy details`
    - `Scan Details`
    - `Complications Found on Ultrasound`
    - `Management of complications identified`
    - `Other information`
    - `Comments`
  - Intentional difference from event stage:
    - `Patient Demographics` omitted because those fields now live as TEAs

- [x] Port ultrasound event data into tracker on QA
  - Source:
    - event program `Ks8KD6s1E2M`
  - Result:
    - `19` TEIs
    - `19` enrollments
    - `19` scan events
  - Current QA sample contains:
    - `19` distinct patient keys
    - `0` repeated patient keys

- [x] Confirm ultrasound tracker opens with visible enrollment line list
  - Initial issue:
    - tracker opened into search-only behavior with no obvious line list
  - Current note:
    - this was later corrected on QA by the user
  - Future troubleshooting hint:
    - if the line list disappears again, check the tracker program's front-page list behavior before assuming a data-porting failure

- [x] Verify rerun-safe ultrasound migration planning
  - Script now re-plans to:
    - `0` TEIs
    - `0` enrollments
    - `0` events
  - Important API caution:
    - some legacy tracker/enrollment endpoints on this instance return empty objects when `fields=` is used
    - use unprojected readback for safer rerun detection

## Analytics Follow-up

- [ ] Validate tracker pre/post improvement analytics with real data
  - Implemented live:
    - score-summary TEAs
    - enrollment-level improvement indicators
    - improvement dashboard tiles
  - Current operational constraint:
    - sync found no usable completed pre/post test event data to backfill
  - Validation path:
    - capture real pre-test and post-test submissions
    - rerun `enhance_tracker_pre_post_model.py --apply`
    - confirm improvement tiles populate as expected

- [ ] Reconcile broader spec against live QA metadata
  - Mark each major spec item as:
    - live
    - partial
    - missing
    - superseded
  - Priority areas:
    - qualitative programs
    - aggregate logbooks
    - any remaining tracker analytics ambition beyond the current live model

## Documentation Follow-up

- [ ] Keep `docs/seed-pocus-program-rules-indicators.md` aligned with live state after future mutations
- [ ] Keep `handoff.md` short and current as the session entrypoint
- [ ] Add browser-QA outcomes back into the handoff docs once confirmed
- [ ] Record any future dashboard sharing changes after the dashboards move beyond private implementation access
- [ ] Update end-user training and user manual language if the ultrasound tracker replaces the event workflow in production

## Evidence Files

- Tracker handoff:
  - `docs/seed-pocus-program-rules-indicators.md`
- Root entrypoint:
  - `handoff.md`
- Tracker indicator create result:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_program_indicator_create_2026-03-12T12-24-33Z.json`
- Tracker OSCE comments and indicator display result:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_osce_comments_and_indicator_display_result_2026-03-12T12-43-49Z.json`
- Tracker latest form rebuild:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_form_rebuild_result_2026-03-12T12-51-35Z.json`
- Final-leg repair accountability:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_final_leg_repair_accountability_2026-03-13T08-50-49Z.json`
- Dashboard final readback:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_dashboard_final_readback_2026-03-13T12-03-00Z.json`
- Tracker pre/post model readback:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_prepost_model_readback_2026-03-13T12-41-00Z.json`
- Quantitative accountability set:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/quantitative_layout_accountability_2026-03-12T09-55-29Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/quantitative_checkbox_cleanup_accountability_2026-03-12T11-11-10Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/quantitative_longtext_cleanup_accountability_2026-03-12T11-17-53Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/quantitative_numbering_cleanup_accountability_2026-03-12T11-34-58Z.json`
- Aggregate recovery and QA:
  - `docs/pocus-final-leg-qa-results-2026-03-23.md`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/aggregate_dataset_ou_repair_accountability_2026-03-23T16-14-38Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/aggregate_hybrid_form_rebuild_accountability_2026-03-23T17-41-54Z.json`
- Ultrasound tracker build and port:
  - `docs/pocus-ultrasound-tracker-transition-spec-2026-04-08.md`
  - `docs/pocus-ultrasound-porting-assessment-2026-04-08.md`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/ultrasound_tracker_section_repair_apply_2026-04-08T10-45-03Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/ultrasound_tracker_port_apply_2026-04-08T11-03-57Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/ultrasound_tracker_port_plan_2026-04-08T11-06-36Z.json`
- Event-form repair and browser-proof artifacts:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/quantitative_duplicate_stage_cleanup_2026-03-24T12-21-22Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/ipdcf_quant_repair_result_2026-03-24T14-27-06Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/in_scope_event_forms_result_2026-03-24T17-24-45Z.json`
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/live_event_restore_snapshot_2026-03-24T17-10Z.json`

## Suggested Working Order

1. Browser QA for Course Assessment, IPDCF, and Quantitative Patient
2. Final aggregate save-and-reopen smoke test
3. Browser QA for tracker Capture behavior
4. Validation of tracker improvement analytics with real data
5. Spec-to-live reconciliation
