# POCUS to POC Rename Action Plan

Status: executed on March 13, 2026 for the live visible-prefix cleanup. This document now serves as the historical plan and rationale for the completed rename pass.

## Purpose

This document defines the safe execution order for changing live metadata naming from `POCUS` to `POC` across the POCUS DHIS2 implementation.

This is a planning document only. It does not authorize or apply live mutations.

## Why This Needs A Controlled Pass

The current environment is mixed-state:

- many indicators and data elements already use `POC - ...`
- core programs and datasets still use `POCUS - ...`
- newly created dashboards and analytics objects currently use `POCUS - ...`
- several scripts and audits in the repo still filter or label on `POCUS`

Because of that, an ad hoc rename would create inconsistency or break tooling assumptions.

## Inventory Baseline

Reference inventory:

- `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_to_poc_rename_inventory_2026-03-13T12-10-00Z.json`

Current live object counts identified for rename review:

- programs: `7`
- datasets: `2`
- dashboards: `4`
- visualizations: `8`
- event charts: `31`
- custom forms: `11`
- program stages: `10`
- data elements with `POCUS` still present in visible naming fields: `33`

## Rename Scope

### Wave 1: Primary Navigation Objects

These are the highest-priority rename targets because users encounter them directly in navigation:

- programs
- datasets
- dashboards

Examples:

- `POCUS - Course Assessment`
- `POCUS - Individual Patient Data Collection Form`
- `POCUS - Maternity Ward Logbook`
- `POCUS - Ultrasound Logbook`
- `POCUS - Training Outcomes`

### Wave 2: In-Workflow Presentation Objects

These affect what users see while entering or reviewing data:

- program stages
- data entry forms
- selected data element labels or `formName` values

Examples:

- `POCUS - Test`
- `POCUS - OSCE Evaluation`
- `POCUS - Form - Pretest`
- `POCUS - Form - OSCE Evaluation`

### Wave 3: Analytics Object Labels

These affect reporting and dashboards:

- event charts
- visualizations

Examples:

- `POCUS - Clinical Record Review - Reviewed records`
- `POCUS - Facility Logbook Review - Referral rate`

### Wave 4: Repo And Documentation Alignment

These are not live metadata objects, but they must be updated immediately after the live rename:

- dashboard build scripts
- prefix audits and filter-based utilities
- technical continuity docs
- TOR documentation package where naming is intended to reflect live state

## Recommended Execution Order

1. capture fresh backups of all affected live objects
2. rename programs and datasets first
3. rename dashboards and analytics objects second
4. rename stages, forms, and user-facing workflow labels third
5. rename data element visible naming fields selectively where required
6. verify readback after each wave
7. update repo scripts that still assume `POCUS`
8. update repo documentation to match the new live naming

## Backup Requirements

Before any rename wave:

- back up full payloads for affected objects
- include sharing and user-access fields
- timestamp artifacts in UTC
- separate backups by object type for clean rollback

Minimum backup targets:

- `programs`
- `dataSets`
- `dashboards`
- `visualizations`
- `eventCharts`
- `programStages`
- `dataEntryForms`
- affected `dataElements`

## Risk Notes

### Script Breakage Risk

Several scripts still assume `POCUS` in names or filters. A live rename without repo follow-up can cause:

- audit undercounting
- missed objects in alignment checks
- incorrect dashboard rebuild assumptions

### Documentation Drift Risk

The TOR deliverable set and technical continuity docs currently describe the implemented system using `POCUS` in many places. These will become stale immediately after a live rename unless updated in the same workstream.

### Partial Rename Risk

A partial rename is worse than no rename. The goal should be a coherent visible naming model, not scattered substitutions.

## Recommended Rename Rule

Use the following naming rule unless a stronger local convention is approved:

- replace leading `POCUS` with `POC`
- keep the rest of the object title unchanged unless the current title is already being improved for clarity

Examples:

- `POCUS - Course Assessment` → `POC - Course Assessment`
- `POCUS Trainee Progress Tracker` → `POC Trainee Progress Tracker`
- `POCUS - Training Outcomes` → `POC - Training Outcomes`

## Decision Boundary

The rename should proceed only when:

- the full target list is approved
- fresh backups are captured
- the repo follow-up set is included in the same task
- the user explicitly approves the live rename pass

## Post-Rename Verification

After the rename pass, verify:

- programs and datasets are discoverable under `POC`
- dashboards and tiles render with updated names
- form links still work
- no sharing changed unintentionally
- repo scripts no longer miss renamed objects because of hard-coded `POCUS` filters
