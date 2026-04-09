# POCUS Metadata Workbook Guide

## Purpose

Operational guide for maintaining the clean, validated, and documented metadata workbook.

## Workbook In Scope

- Primary workbook source:
  - `/Users/sean/Downloads/Seed/POCUS workbook.xlsx`
- This guide documents how that workbook should be interpreted, validated, and maintained against the implemented DHIS2 configuration and local maintenance artifacts.

## Source-of-Truth Rules

- The workbook is the planning and structuring artifact for metadata design.
- The implemented DHIS2 configuration is the source of truth for what is actually live.
- Local extracted artifacts under `docs/seed-extracted/POCUS workbook_xlsx_xml/` are the operational bridge between the workbook and the live instance.
- If the workbook, local extracted artifacts, and live metadata disagree, resolve in this order:
  1. confirm the intended requirement from the source tool or approved design
  2. confirm the current live state by API readback
  3. update the workbook and local maintenance artifacts so they do not drift

## Workbook Tabs And Coverage

The current workbook exposes these main tabs:

- `IDs`
- `OptionSets`
- `Data Elements`
- `Data Element groups`
- `Program`
- `Program stages`
- `Program stage sections`
- `Tracked Entity Attributes`
- `Indicator types`
- `Indicators`

These tabs cover the core DHIS2 object groups needed for:

- tracker configuration
- aggregate dataset configuration
- option set definition
- tracked entity attribute definition
- indicator setup

## Expected Role Of Each Tab

- `IDs`
  - UID inventory and reserved identifier pool
  - use for stable object assignment, not ad hoc regeneration
- `OptionSets`
  - option set names, UIDs, codes, and option values
  - keep option codes and visible labels stable once live use begins
- `Data Elements`
  - core DE definitions including value type, aggregation type, UID, code, description, and form-facing naming
- `Data Element groups`
  - grouping layer for maintenance and bulk management
- `Program`
  - program-level structure, TEA attachment, stage mapping, and compulsory flags
- `Program stages`
  - stage-level structure and PSDE order
- `Program stage sections`
  - section design layer, even if live POCUS custom forms currently carry most presentation grouping
- `Tracked Entity Attributes`
  - registration and enrollment-facing tracker attributes
- `Indicator types`
  - indicator factor/number reference
- `Indicators`
  - classic aggregate indicator definitions

## Current Live Modeling Notes

- Live POCUS programs: `7`
- Live POCUS datasets: `2`
- Tracker custom forms and survey custom forms currently carry most of the user-facing structure.
- `programStageSections` are not currently the live source of UI grouping for the POCUS programs.
- For tracker work, registration and demographics are handled through TEAs, while test and OSCE capture are stage-based.
- Dashboard documentation should reflect the current live dashboard layer and its sharing state; broader user access should still be treated as a separate controlled change.

Reference:

- `docs/seed-extracted/POCUS workbook_xlsx_xml/live_instance_source_of_truth_2026-03-11.md`

## Naming And Identifier Conventions

### UIDs

- Treat workbook UIDs as controlled identifiers.
- Do not recycle or casually replace UIDs after an object is live unless a deliberate migration is required.
- Use UID-based matching whenever possible during maintenance and repair.

### `name`

- `name` should remain administratively descriptive.
- Search-oriented naming changes are acceptable only if they do not degrade user understanding or break traceability.
- Do not use bulk rename operations without checking user-facing impact.

### `shortName`

- `shortName` must be populated and kept unique within the relevant object group.
- Keep it concise enough for DHIS2 display contexts and export usability.
- Indicator scripts in this repo consistently rely on explicit `shortName` values; keep the workbook aligned with that expectation.

### `code`

- Use codes as stable technical identifiers where available.
- Do not assume every live object already has a meaningful code; older rows may still rely primarily on UID matching.
- If introducing or changing codes, treat them as technical identifiers and validate downstream script assumptions first.

### `formName`

- `formName` is user-facing and should be protected from search-oriented cleanup that harms data-entry clarity.
- If `name` and `formName` diverge, preserve the data-entrant wording in `formName`.

## User-Facing Label Rules

- User-facing labels must follow the paper tool intent unless there is an approved reason to diverge.
- Do not degrade readability in pursuit of naming consistency.
- For forms, prefer:
  - user-readable question wording in `formName`
  - maintenance-friendly object naming in `name` and `shortName`
- For tracker and custom-form work, treat visible prompts, ordering, and section wording as protected surfaces.

## Option Set And Category Combo Rules

- Keep option labels stable once user training or live data entry has started.
- Keep option codes stable for analysis and script compatibility.
- Validate all option set references from DEs and TEAs before live import.
- Category combo changes require extra care because they affect data structure, not just presentation.
- If an object uses the default combo live, do not introduce a non-default combo without a clear data model reason and explicit validation.

## Tracker Versus Aggregate Modeling Rules

### Tracker

- Use tracker for individual-level capture and stage-based event logic.
- TEAs should hold registration or enrollment context, not stage question content.
- Program indicators must preserve full definitions on update; partial updates are not safe.

### Aggregate

- Use datasets for count and service-volume workflows such as logbooks.
- Respect dataset sections and category combo structure when adjusting aggregate tools.
- Validate denominator assumptions before building aggregate indicators.

## Workbook-To-Live Validation Workflow

Use this sequence whenever workbook changes are intended to move toward live implementation:

1. Confirm the intended change against the source tool and approved logic.
2. Check whether the live instance already differs from the workbook.
3. Update the workbook row(s) first if the workbook is stale.
4. Update any local extracted operational artifacts that encode the same structure.
5. Capture fresh live backup payloads before mutation.
6. Run dry-run or read-only validation where possible.
7. Apply the smallest safe live change.
8. Run direct readback from the API.
9. Update handoff and documentation artifacts so the workbook, repo docs, and live state stay aligned.

## Files That Must Not Drift

These files currently act as operational companions to the workbook and must stay aligned:

- `docs/seed-extracted/from-downloads/`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/custom_forms_metadata_payload.json`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_forms_ou_repair_*.json`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_form_alignment_matrix_*`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/program_rules_manifest.md`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/Program.csv`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/Program stages.csv`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/ProgramStageDataElements.csv`

Reference:

- `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_metadata_maintenance_sop.md`

## Change-Control Process

For workbook-maintenance changes:

1. Identify affected object types and live surfaces.
2. Decide whether the change is planning-only or live-impacting.
3. If live-impacting, capture backups before any mutation.
4. If user-facing surfaces are affected, obtain explicit approval first.
5. Record the exact artifact paths for:
   - workbook-related inputs
   - backup payloads
   - mutation outputs
   - verification outputs
6. Update continuity docs after the change.

## Sharing-Settings Preservation Requirements

- Sharing settings are part of the effective metadata definition.
- A live update that wipes sharing is a broken update, even if the object body is otherwise correct.
- Before mutating live objects, capture sharing-related fields needed for restore and verify them after writeback.
- Do not send unsafe partial metadata payloads for high-risk objects such as:
  - `programIndicators`
  - `indicators`
  - `programStages`
  - `dataSets`
  - `dataEntryForms`
  - dashboards and related analytics objects

## Import, Backup, And Rollback Notes

- Always back up live JSON payloads before writes.
- Use UTC timestamps and object-scope names for backup artifacts.
- Prefer restore-safe full-body payloads over optimistic partial updates.
- After every mutation:
  - run API readback
  - verify functional fields
  - verify sharing
  - update the handoff docs

## Known Maintenance Risks

- Some older live objects may have incomplete or inconsistent technical fields such as `code`.
- Some POCUS-linked objects are valid live dependencies even when their names do not follow the current prefix preference.
- Survey and tracker UX is heavily carried by custom forms, so workbook correctness alone does not guarantee usable live presentation.
- Indicator math may still be limited by the underlying data model even when workbook definitions look complete.

## Recommended Maintenance Cadence

- On every change:
  - validate workbook rows against intended live scope
  - capture backups before mutation
  - perform readback verification after mutation
- Weekly:
  - run workbook-to-live consistency review
  - review drift across custom forms, rules, and indicators
- Before stakeholder handoff:
  - confirm workbook, live metadata, and repo documentation are aligned
