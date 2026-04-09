# POCUS Tooling Maintenance Guide

## Related Documents

Use this guide with:

- `docs/pocus-documentation/metadata-workbook-guide.md` for workbook governance and source-of-truth rules
- `docs/seed-pocus-program-rules-indicators.md` for implementation continuity
- `docs/live-status-checklist.md` and `docs/pocus-final-leg-qa-runbook.md` for verification workflows

## Purpose

Technical guide for the local scripts and maintenance workflow used to build, repair, validate, and document POCUS DHIS2 metadata.

## Scope

This guide covers the local scripts in `/Users/sean/Documents/GitHub/dhis2Sync` that are used to:

- rebuild custom forms
- create and repair indicators
- verify live metadata by API
- align workbook-derived structure with live forms
- recover from live metadata regressions

It is not a user manual. It is an operator and maintainer guide.

## Environment Assumptions

- Working repo: `/Users/sean/Documents/GitHub/dhis2Sync`
- Live QA instance credentials are loaded from `.env.qa`
- Operational artifacts are written into:
  - `docs/seed-extracted/POCUS workbook_xlsx_xml/`

## Script-Specific References

Use the script-level references in `docs/pocus-documentation/tools/` for detailed operating notes by tool:

- `docs/pocus-documentation/tools/README.md`
- `docs/pocus-documentation/tools/rebuild-tracker-forms.md`
- `docs/pocus-documentation/tools/rebuild-quantitative-forms.md`
- `docs/pocus-documentation/tools/patch-tracker-osce-comments-and-indicators.md`
- `docs/pocus-documentation/tools/create-tracker-indicators.md`
- `docs/pocus-documentation/tools/repair-forms-and-orgunits.md`
- `docs/pocus-documentation/tools/post-import-qa.md`
- `docs/pocus-documentation/tools/form-alignment-matrix.md`
- `docs/pocus-documentation/tools/indicator-audit.md`
- `docs/pocus-documentation/tools/prefix-audit.md`
- `docs/pocus-documentation/tools/implicit-grouping-report.md`
- `docs/pocus-documentation/tools/sync-tracker-test-rules.md`
- `docs/pocus-documentation/tools/restore-form-html.md`
- `docs/pocus-documentation/tools/rollback-form-tokens.md`
- `docs/pocus-documentation/tools/inspect-element.md`

## Tooling Inventory

### Primary Live-Mutation Scripts

- `rebuild_tracker_forms.py`
  - rebuilds and writes the tracker test form and tracker OSCE form
- `rebuild_quantitative_forms.py`
  - rebuilds and writes the quantitative patient and midwife custom forms
- `poc_create_tracker_indicators.py`
  - creates the additional tracker program indicators
- `patch_tracker_osce_comments_and_indicator_display.py`
  - creates OSCE comment DEs if missing
  - updates OSCE stage ordering
  - rewrites the OSCE form
  - updates tracker indicator display metadata
- `pocus_repair_forms_and_ou.py`
  - broader repair script for custom forms and org-unit related alignment

### Primary Read-Only / QA Scripts

- `pocus_post_import_qa.py`
  - API-only QA across programs, stages, forms, data elements, TEAs, datasets, and option sets
- `pocus_form_alignment_matrix.py`
  - compares custom-form structure against workbook-derived expectations
- `poc_indicator_audit.py`
  - audits live classic indicators and program indicators
- `poc_prefix_audit.py`
  - audits name, shortName, and formName prefix consistency
- `pocus_implicit_grouping_report.py`
  - reports grouping structure implied by current metadata and forms
- `pocus_sync_tracker_test_rules.py`
  - tracker-rule oriented sync and maintenance support

### Recovery / Inspection Scripts

- `restore_prechange_form_html.py`
  - restores prior form HTML from backup payloads
- `rollback_pocus_form_tokens.py`
  - rolls back token-related form changes
- `inspect_element.py`
  - quick metadata inspection helper

## Script Responsibilities

### `rebuild_tracker_forms.py`

Use when:

- tracker form HTML must be regenerated from the local generator logic

Writes:

- tracker test form backup
- tracker OSCE form backup
- updated `dataEntryForms` payload for `FzoZ9yWlDNk` and `yQkP5ABjk4U`
- rebuild result artifact

Risk level:

- high, because it changes protected presentation surfaces

### `rebuild_quantitative_forms.py`

Use when:

- quantitative survey custom form layout or entry widgets must be regenerated

Writes:

- QPS and QMWS form backups
- updated quantitative `dataEntryForms`
- quantitative rebuild result artifact

Risk level:

- high, because it changes protected presentation surfaces

### `poc_create_tracker_indicators.py`

Use when:

- tracker program indicators need to be created from scratch

Writes:

- full tracker program indicator backup before create
- create result artifact

Risk level:

- medium to high, because program indicator metadata affects analytics and Capture behavior

### `patch_tracker_osce_comments_and_indicator_display.py`

Use when:

- OSCE comment DEs and OSCE stage ordering need maintenance
- OSCE form needs to be regenerated after comment-structure changes
- tracker indicator `displayInForm` behavior needs maintenance

Critical note:

- This script previously used an unsafe partial update path for tracker program indicators.
- It has been patched locally to preserve full indicator fields and not drop the stage form link when rewriting the OSCE stage.

Risk level:

- very high, because it touches:
  - program stages
  - data entry forms
  - data elements
  - program indicators

### `pocus_post_import_qa.py`

Use when:

- you need broad API-only validation without mutating live metadata

Outputs:

- summary JSON
- detailed JSON
- detailed CSV

Risk level:

- low, read-only

### `pocus_form_alignment_matrix.py`

Use when:

- you need evidence of whether custom forms align with workbook/paper structure

Outputs:

- alignment matrix artifacts
- preview-support evidence

Risk level:

- low, read-only

## Safe Execution Order

Use this order unless a narrower one-off fix is clearly safer:

1. Read source documents and handoff
2. Run read-only QA
3. Capture fresh live backups
4. Apply the smallest live mutation needed
5. Run direct readback verification
6. Update continuity docs

In practice:

1. `pocus_post_import_qa.py`
2. `pocus_form_alignment_matrix.py` or targeted API readbacks
3. capture fresh backups
4. one of:
   - `rebuild_tracker_forms.py`
   - `rebuild_quantitative_forms.py`
   - `poc_create_tracker_indicators.py`
   - `patch_tracker_osce_comments_and_indicator_display.py`
   - `pocus_repair_forms_and_ou.py`
5. direct readback verification
6. `handoff.md` and technical handoff update

## Backup Expectations

Before any live mutation:

- save full live payloads for affected objects
- include sharing-related fields for restore
- timestamp every artifact in UTC
- keep object scope explicit in filenames

Minimum mutation backup targets:

- `dataEntryForms`
- `programStages`
- `programIndicators`
- `indicators`
- `dataElements` when creating or changing them

## Read-Only QA Versus Live Mutation

### Read-Only QA

Use when:

- validating state
- investigating regressions
- confirming whether an issue is metadata-side or UI-side

Preferred tools:

- `pocus_post_import_qa.py`
- direct API readbacks
- `pocus_form_alignment_matrix.py`
- `poc_indicator_audit.py`

### Live Mutation

Use only when:

- the defect is confirmed
- the affected object scope is known
- fresh backups exist
- the user has approved protected-surface changes where required

Preferred principle:

- smallest affected scope first

## Known Failure Modes

### Partial Metadata Updates

- DHIS2 may accept partial updates that appear successful but drop functional fields or sharing.
- This is especially dangerous on:
  - `programIndicators`
  - `indicators`
  - `programStages`
  - `dataEntryForms`

### Form Attachment Drift

- A form object can exist while the stage or dataset link to it is missing or stale.
- Always verify both:
  - the `dataEntryForm` object
  - the stage or dataset readback link

### UI Cache Versus Live Payload

- Capture can appear stale even when the live form payload is already corrected.
- Distinguish:
  - API-confirmed live state
  - browser-rendered current state

### Sharing Regression

- A technically valid write that wipes sharing is a failed deployment.
- Sharing must be backed up and verified after live writes.

## Recovery Workflow

When a live regression is detected:

1. stop non-recovery work
2. identify the smallest affected object scope
3. pull current live payload
4. compare with the most recent pre-change backup
5. restore the smallest safe scope first
6. verify by direct API readback
7. verify by browser/Capture if the issue is presentation-related
8. update the accountability artifact and handoff docs

Primary recovery tools:

- `restore_prechange_form_html.py`
- `rollback_pocus_form_tokens.py`
- targeted restore payloads from backup artifacts

## Documentation Update Workflow

After every substantive live change:

1. update `docs/seed-pocus-program-rules-indicators.md`
2. update `handoff.md`
3. update `docs/live-status-checklist.md` if operational status changed
4. add or reference the accountability artifact path
5. update the polished deliverable docs under `docs/pocus-documentation/` if the change affects long-lived guidance

## Practical Rule Set

- Read-only QA first.
- Back up before every live write.
- Preserve sharing on every high-risk object update.
- Prefer full-body restore-safe payloads over optimistic partial updates.
- Verify by API readback, not just import success.
- Treat browser QA and API QA as different layers.
