# POCUS Final-Leg QA Runbook

Date: March 13, 2026  
Repo: `/Users/sean/Documents/GitHub/dhis2Sync`  
Instance: `https://dev-dhis2.seedglobalhealth.org`

## Purpose

This runbook turns the remaining POCUS checklist into a single execution pass for browser and Capture QA. It does not authorize live metadata mutation. If QA finds an issue on a protected surface, capture evidence first, then take a fresh backup and get explicit approval before changing live form presentation.

## Source Documents

- `handoff.md`
- `docs/seed-pocus-program-rules-indicators.md`
- `docs/live-status-checklist.md`

## Scope For This Pass

1. Tracker Capture QA
2. Quantitative browser QA
3. Tracker analytics decision capture
4. Spec-to-live reconciliation notes

## Preflight

Before opening the instance:

- Confirm the live QA instance URL is still `https://dev-dhis2.seedglobalhealth.org`.
- Treat the live instance as source of truth.
- Do not rerun mutation scripts unless QA identifies a concrete defect and the backup/approval workflow is completed first.

## Evidence Convention

For each item below, record:

- date and tester name
- object id
- pass or fail
- concise observation
- screenshot path if captured
- follow-up action if failed

Suggested evidence file:

- `docs/pocus-final-leg-qa-results-2026-03-13.md`

## Step 1: Tracker Test Form QA

Form:

- merged test stage `PKSwRZ8G4B6`
- data entry form `FzoZ9yWlDNk`

Checks:

1. Open a tracker event for the merged test stage.
2. Select `Pre-test`.
3. Confirm only pre-test questions render.
4. Answer all 10 questions and save.
5. Re-open and confirm saved answers persist.
6. Select `Post test`.
7. Confirm only post-test questions render.
8. Answer all 10 questions and save.
9. Re-open and confirm saved answers persist.
10. Confirm no reference images appear anywhere on the form.
11. Confirm no technical seed labels or placeholder text are visible.

Pass criteria:

- selector correctly gates pre/post blocks
- all 10 answers save and reload in each mode
- no images are visible
- no technical labels are visible

If failed:

- capture screenshot(s)
- note exact question number and selector state
- stop before making any form HTML edits

## Step 2: Tracker OSCE Form QA

Form:

- OSCE stage `ZqHWdbIE9f5`
- data entry form `yQkP5ABjk4U`

Checks:

1. Open a tracker event for the OSCE stage.
2. Confirm rubric sections render in paper-tool order.
3. For each scored row, select a score and save.
4. Re-open and confirm saved scores persist.
5. Enter text into all 6 section comment boxes and the final comments box.
6. Save and re-open.
7. Confirm all 7 comment fields persist.

Comment data elements:

- `NzLOtXN4CEu`
- `tQOIrxA8nzY`
- `drAouJzreGf`
- `vF7knzHkPkU`
- `XaP4A2UDbUy`
- `XQCBLscgLzj`
- `hpQc8tCsx6Z`

Pass criteria:

- rubric layout is intact
- all score controls save and reload
- all 7 comment fields save and reload

If failed:

- capture screenshot(s)
- note section name and failing data element if known
- stop before changing form structure

## Step 3: Tracker Indicator Visibility QA

Program:

- `POCUS Trainee Progress Tracker`

Checks:

1. Open tracker data entry in Capture at the merged test stage.
2. Confirm an indicator widget is visible during entry if Capture exposes it for the current view.
3. Confirm at least one pre-test or post-test indicator is shown.
4. Open tracker data entry in Capture at the OSCE stage.
5. Confirm at least one OSCE indicator is shown.

Known constraint:

- API confirms `displayInForm = true`, but UI visibility still needs browser confirmation.

Pass criteria:

- indicator widget appears where expected in Capture
- at least one test-stage indicator and one OSCE-stage indicator are visible

If failed:

- capture screenshot(s)
- note exact Capture route and stage
- do not assume metadata failure until UI path is confirmed

## Step 4: Quantitative Patient Survey QA

Program stage:

- `u8uTN2UL2cC`

Checks:

1. Open the quantitative patient survey form in browser.
2. Confirm all visible entry fields render.
3. Confirm no technical labels appear.
4. Confirm no fake numbering remains.
5. Confirm long-text fields start empty.
6. Confirm key option groups do not overflow horizontally.

Pass criteria:

- layout is readable without overflow defects
- user-facing text matches the paper tool intent
- fields are interactable and visibly clean

If failed:

- capture screenshot(s)
- note question number and defect type

## Step 5: Quantitative Midwife Survey QA

Program stage:

- `x1b6OtRwhHp`

Checks:

1. Open the quantitative midwife survey form in browser.
2. Confirm all visible entry fields render.
3. Confirm option-set layout is acceptable.
4. Confirm labels match the paper tool.
5. Confirm long-text fields start empty.

Pass criteria:

- form is readable and usable
- labels are paper-aligned
- no technical metadata noise is visible

If failed:

- capture screenshot(s)
- note question number and defect type

## Step 6: Analytics Decision

Decision to record:

- implement tracker pre/post improvement analytics now
- or defer until the data model is strengthened

Current blocker:

- pre-test and post-test are separate events
- no stored score DE exists for cross-event comparison

Allowed outcomes for this session:

- `Deferred`
- `Implement with stored score DEs`
- `Implement with derived score writeback`

Record:

- chosen path
- rationale
- whether it requires protected-surface changes
- whether it requires new metadata objects

## Step 7: Spec-to-Live Reconciliation

For each remaining major spec item, mark one status:

- `live`
- `partial`
- `missing`
- `superseded`

Priority buckets:

- qualitative programs
- aggregate logbooks
- any remaining tracker analytics ambition beyond the current live model

Minimum output:

- one line per item
- current status
- short reason
- next action, if any

## Mutation Boundary

Do not change live metadata during this runbook unless all of the following are true:

1. a concrete defect was observed
2. the affected object scope is identified
3. a fresh live backup is saved into the workspace
4. explicit approval is obtained for protected-surface changes
5. a post-change verification readback is planned

## Relevant Files If A Fix Is Needed

- `rebuild_tracker_forms.py`
- `patch_tracker_osce_comments_and_indicator_display.py`
- `poc_create_tracker_indicators.py`
- `rebuild_quantitative_forms.py`

## Suggested Closeout

After QA:

1. write results into `docs/pocus-final-leg-qa-results-2026-03-13.md`
2. update `docs/seed-pocus-program-rules-indicators.md`
3. update `handoff.md`
4. carry forward only unresolved items
