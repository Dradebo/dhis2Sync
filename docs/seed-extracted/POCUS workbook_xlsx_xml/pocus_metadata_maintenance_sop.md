# POCUS Metadata Maintenance SOP (Operational)

Date: 2026-03-11
Scope: POCUS custom forms, sections, program rules, and indicator-ready structure on `https://dev-dhis2.seedglobalhealth.org`.

## 1) What is already in place (from latest QA)

- Total aligned rows: `217`
- Form alignment status: `217/217 aligned`
- Forms covered: `11` (9 program stages + 2 datasets)
- Required field coverage in source-tool congruence check:
  - Required total: `0`
  - Required missing: `0`
  - Cross-form structural issues: `[]`
- Stage form mapping blockers: none

## 2) Files that must not drift

Treat these as source-of-truth for maintenance:

- `docs/seed-extracted/from-downloads/` (paper-tool text extracts)
- `docs/seed-extracted/POCUS workbook_xlsx_xml/custom_forms_metadata_payload.json`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_forms_ou_repair_*.json` (latest run artifact)
- `docs/seed-extracted/POCUS workbook_xlsx_xml/pocus_form_alignment_matrix_*` (QA evidence)
- `docs/seed-extracted/POCUS workbook_xlsx_xml/program_rules_manifest.md` (skip logic rules)
- `docs/seed-extracted/POCUS workbook_xlsx_xml/Program.csv`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/Program stages.csv`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/ProgramStageDataElements.csv`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/custom_forms_stabilization_2026-03-06.md`

## 3) Daily change workflow

1. Freeze branch and back up live JSON payloads before writes.
2. Update paper source interpretation first in `/from-downloads`.
3. Update `custom_forms_metadata_payload.json` and any changed `ProgramStageDataElements.csv` mappings.
4. Run dry-run repair for layout + OU + form binding changes.
5. Apply only if dry run matches expectation.
6. Re-run alignment matrix and paper congruence checks.
7. Do a no-go review if:
   - any `requiredMissing > 0`
   - any `statusCounts.aligned != total`
   - any required `requiredTotal > 0` with `requiredMissing > 0`
8. Publish and notify data-entry leads with a short regression note.

## 4) Release gate

Allow publish only if all pass:

- No blockers from gap analyses
- `programCountMatch` pass
- `optionSetReferences` pass
- Stage/form count parity remains stable
- Cross-form user flow notes approved by a lead reviewer

## 5) Known current maintenance risks

- Data element codes in API payloads are intentionally blank in some rows; do not treat this as a blocker if mapping by UID works.
- Two survey programs previously had access issues (`read`/`write` false) in earlier logs. Verify access control after each deploy.
- OSCE and dataset sections can appear visually dense even when logically aligned; treat readability changes as UX tasks, not structural blockers.

## 6) Emergency rollback sequence

If deployment impacts data entry:

1. Restore last known-good `pocus_forms_ou_repair_*` payload.
2. Re-run import with `--dry-run` first to confirm it restores expected state.
3. Apply rollback payload.
4. Re-run alignment matrix and blockers scan.
5. Announce rollback and lock source files until a corrected package is prepared.

## 7) Recommended cadence

- Weekly: run full matrix + requiredness audit.
- Bi-weekly: full manual walkthrough with paper tool order for all 11 forms.
- On every change: run quick dry-run validation and attach report to handoff note.
