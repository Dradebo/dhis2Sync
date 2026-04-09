# POCUS Custom Forms Stabilization (March 6, 2026)

## Objective
Keep POCUS custom forms correct and durable across metadata updates, with QA that fails fast on form regressions.

## What Was Already Done (from prior docs)
- Section scaffolding implemented for 2 datasets + 9 program stages.
- Program-rule skip logic implemented for the 3 high-volume event tools.
- Form HTML attached for 11 entities (9 stages + 2 datasets).
- Stage mapping repair completed for previously empty canonical stages.
- Entry-consideration pass and design-standards pass completed.

Primary references:
- `custom_forms_implementation_log.md`
- `custom_forms_deployment_report.json`
- `custom_forms_gap_analysis_after_step2.json`
- `qa_form_runtime_report.json`
- `entry_considerations_report.json`

## Recurring Failure Pattern
- Partial metadata `UPDATE` writes on `programStages` and `dataSets` removed linked structures:
  - `programStageDataElements`
  - `dataSetElements`
  - `dataEntryForm`
- This caused form loss on:
  - `PKSwRZ8G4B6`, `P6RW7ZCku9T`, `ZqHWdbIE9f5`
  - `cvbuXhPaoXv`, `kiRLtIkWxiT`

## Why It Was Missed Earlier
- QA script focused stage-link validation on event programs and did not enforce `dataEntryForm` presence on all discovered stages/datasets.
- Some gap snapshots used aggregate list fetches that did not reliably represent `dataEntryForm` state, creating confusion and false positives.

## Stabilization Changes Applied
- Recovery import applied using enriched metadata objects with required fields and explicit links/forms.
- Live verification restored:
  - Stage DE counts: `10`, `10`, `3`
  - Dataset DE counts: `6`, `14`
  - All 5 target entities have linked `dataEntryForm`.
- `pocus_post_import_qa.py` hardened:
  - Validates `dataEntryForm` on all discovered POCUS stages.
  - Validates `dataEntryForm` on all discovered POCUS datasets.
  - Validates `programStageDataElements` for all discovered stages (not just event-program branch).
  - Adds check counters:
    - `programStageFormsChecked`
    - `dataSetFormsChecked`

## Mandatory Safe Workflow (Going Forward)
1. Run metadata import dry-run first:
   - `POST /api/metadata?importStrategy=CREATE_AND_UPDATE&atomicMode=ALL&dryRun=true`
2. Do not submit partial objects for `programStages`/`dataSets`.
3. Include mandatory core fields when updating those objects:
   - ProgramStage: at least `id`, `name`, `program`, `repeatable` plus intended fields.
   - DataSet: at least `id`, `name`, `shortName`, `periodType` plus intended fields.
4. Apply import only after dry-run has no errors.
5. Run hardened QA:
   - `python3 pocus_post_import_qa.py --config config.json --summary qa_summary.json --details qa_details.json --details-csv qa_details.csv`
6. Treat any `ProgramStageForm`, `DataSetForm`, or `ProgramStages` blocker as release-blocking.

## Current State
- Post-recovery + hardened QA status: `PASS`
- Blockers: `0`
- Warnings: `0`
