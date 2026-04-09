# POCUS Tool Documentation

This folder contains tool-specific documentation for the local repository scripts used to inspect, validate, repair, and rebuild POCUS DHIS2 metadata.

These are not end-user manuals. They are operator references for technical maintainers.

## Scope Split

Use the documentation according to purpose:

- `docs/pocus-documentation/user-manual.md` for DHIS2 end users entering or reviewing data
- `docs/pocus-documentation/training-manual.md` for onboarding and refresher training
- `docs/pocus-documentation/tooling-maintenance-guide.md` for the full maintenance workflow and guardrails
- files in `docs/pocus-documentation/tools/` for script-specific operating instructions

## Tool Categories

### Live Mutation

- `rebuild-tracker-forms.md`
- `rebuild-quantitative-forms.md`
- `patch-tracker-osce-comments-and-indicators.md`
- `create-tracker-indicators.md`
- `repair-forms-and-orgunits.md`

### Read-Only QA And Audit

- `post-import-qa.md`
- `form-alignment-matrix.md`
- `indicator-audit.md`
- `prefix-audit.md`
- `implicit-grouping-report.md`
- `sync-tracker-test-rules.md`

### Recovery And Inspection

- `restore-form-html.md`
- `rollback-form-tokens.md`
- `inspect-element.md`
