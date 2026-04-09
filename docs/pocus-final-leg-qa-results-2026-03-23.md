# POCUS Final-Leg QA Results

Date: 2026-03-23
Instance: `https://dev-dhis2.seedglobalhealth.org`

## Aggregate Logbooks

- Dataset `cvbuXhPaoXv` `POC - Maternity Ward Logbook`
  - custom form `imVxeoNYbsK` rebuilt and accepted
  - org unit attachment restored to `46` facility-level org units
  - question-2 and question-3 visual subprefix clutter removed
- Dataset `kiRLtIkWxiT` `POC - Ultrasound Logbook`
  - custom form `X8MJWt6fcjM` rebuilt using the March 11 benchmark matrix structure and March 23 live metadata state
  - org unit attachment restored to `46` facility-level org units
  - complications section restored to a single compact matrix
  - `Referral to hospital` moved to the top position in the referrals section and the complications/action matrix
  - antenatal clinic and maternity ward cells remain distinct and were not flattened

## Verification

- latest live readback confirms:
  - MWLB `22` rendered fields
  - USLB `81` rendered fields
  - all expected field IDs present
- Data Entry beta spot check confirmed the custom ultrasound form loads for:
  - dataset `POC - Ultrasound Logbook`
  - org unit `Mbale Regional Referral Hospital`
  - period `2026 February`

## Remaining QA

- aggregate logbooks still need one end-to-end save-and-reopen smoke test with non-dummy values
- tracker/browser capture QA remains open
- dashboard visualization cleanup remains open for:
  - `OK7Oc8zflvl`
  - `tRU1stBoC77`

## Event Program Follow-Up

- March 24, 2026 browser QA clarified that the remaining event-program issue was functional persistence, not appearance.
- Quantitative Midwife:
  - visible custom controls now write through to real DHIS2 event values after the latest script repair
  - browser proof on live event `mxtsQEoZZlh` confirmed persistence for:
    - `z8quhHnVlH5`
    - `lUsnyJGT4nm`
- Course Assessment:
  - still not complete
  - visible custom Likert choices can be changed in-browser, but the tested event `UapeBizNqIE` still did not retain saved `dataValues`
- IPDCF:
  - stage/data-element attachment remains restored
  - one clean post-republish browser pass is still needed to confirm:
    - question `9` yes/no persistence
    - question `9` reveal/hide behavior for subordinate rows

## Event Artifacts

- `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/in_scope_event_forms_result_2026-03-24T17-09-18Z.json`
- `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/in_scope_event_forms_result_2026-03-24T17-13-19Z.json`
- `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/in_scope_event_forms_result_2026-03-24T17-15-43Z.json`
- `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/in_scope_event_forms_result_2026-03-24T17-22-17Z.json`
- `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/in_scope_event_forms_result_2026-03-24T17-24-45Z.json`
- `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/live_event_restore_snapshot_2026-03-24T17-10Z.json`

## Key Artifacts

- `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/aggregate_hybrid_form_backup_pre_apply_2026-03-23T17-41-54Z.json`
- `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/aggregate_hybrid_form_preview_2026-03-23T17-41-54Z.json`
- `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/aggregate_hybrid_form_rebuild_accountability_2026-03-23T17-41-54Z.json`
- `/Users/sean/Downloads/uslb-beta-mbale-feb-2026-2026-03-23T17-27-33-075Z.png`
