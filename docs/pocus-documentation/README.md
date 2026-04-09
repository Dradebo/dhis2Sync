# POCUS Documentation Package

This folder contains the TOR-aligned documentation package for the POCUS DHIS2 workstream. It is the primary deliverable set for operations, training, maintenance, and handoff.

## How To Use This Package

Use the documents in this order, depending on role:

- program users should start with `user-manual.md`
- trainers and rollout leads should then use `training-manual.md`
- data managers should use the SOPs in `sops/` and `indicator-reference.md`
- technical maintainers should use `metadata-workbook-guide.md` and `tooling-maintenance-guide.md`
- project leads should use `end-of-assignment-report.md` for status, risks, and recommendations

## TOR Deliverables

The following files are the project documentation deliverables for this work:

### Core Guides

- `user-manual.md`
- `training-manual.md`
- `indicator-reference.md`
- `metadata-workbook-guide.md`
- `end-of-assignment-report.md`

### SOP Pack

- `sops/sop-data-entry-and-submission.md`
- `sops/sop-data-quality-review-and-approval.md`
- `sops/sop-indicator-calculation-and-reporting.md`
- `sops/sop-dashboard-access-and-use.md`

## Internal Supporting Documentation

The following files support implementation and maintenance but are not part of the formal TOR deliverable set:

- everything under `tools/`
- continuity and repair artifacts elsewhere in `docs/`

## Relationship To Other Repo Docs

This package is separate from continuity and repair artifacts elsewhere in `docs/`.

Use the following supporting documents when deeper implementation or live-state context is needed:

- `docs/seed-pocus-program-rules-indicators.md` for technical continuity and live-state history
- `docs/live-status-checklist.md` for operational verification status
- `docs/pocus-final-leg-qa-runbook.md` for the final-leg QA workflow
- `docs/pocus-dashboard-spec.md` for the implemented dashboard package and build scope
- `docs/pocus-rename-action-plan.md` for the executed `POCUS` to `POC` rename sequence and historical plan
- `docs/pocus-pre-post-comparison-note.md` for the distinction between side-by-side score visualization and the implemented improvement model
- `docs/seed-extracted/POCUS workbook_xlsx_xml/` for extracted artifacts, backups, and accountability logs

## Current Scope Boundary

This package documents the delivered POCUS configuration and operating model through March 24, 2026.

It includes:

- the live dashboard layer built on March 13, 2026
- the aggregate dataset and form recovery completed on March 23, 2026
- the event-program duplicate-stage cleanup and in-scope form repair completed on March 24, 2026

Current dashboard sharing is private to the implementation user and broader access remains a separate controlled change.

## Maintenance Expectation

When live metadata, indicators, workflows, or reporting behaviors change, update both:

- the relevant continuity docs in `docs/`
- the corresponding long-lived deliverable docs in `docs/pocus-documentation/`
