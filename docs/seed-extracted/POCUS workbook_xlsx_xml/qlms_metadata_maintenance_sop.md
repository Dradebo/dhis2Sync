# QLMS Metadata Maintenance SOP

Date: 2026-03-11
Tool: Qualitative Midwife Survey
Scope: form presentation, stage linkage, data element labels, and safe metadata maintenance for the qualitative midwife tool only.

## Live object map

- Program: `ZAoGcrlSMJ8` `POCUS - Qualitative Midwife Survey`
- Stage: `W59n2jjtC96` `POCUS - Qualitative Midwife Survey`
- Data entry form: `uRIxNh34kd5` `POCUS - Form - POCUS - Qualitative Midwife Survey`
- Data elements:
  - `lIeqGN7ecnU` `POC - QLMS - 1. Outcome Story`
  - `p0A0SFcicat` `POC - QLMS - 2. POCUS Experience`

## Protected surfaces

Do not change these without explicit approval:
- question wording shown to users
- form HTML/CSS
- question order
- whether the tool stays as a two-question narrative form
- the no-scroll input treatment used as the current benchmark

## Safe metadata improvements

Safe without changing tool intent:
- internal notes in workbook artifacts
- indicator additions that do not require form edits
- non-user-facing metadata documentation
- backup and verification artifacts

## Mandatory pre-change backup

Before any live change, capture:
- `/programs/ZAoGcrlSMJ8`
- `/programStages/W59n2jjtC96`
- `/dataEntryForms/uRIxNh34kd5`
- the two linked data elements

Store the payload with a UTC timestamp in `docs/seed-extracted/POCUS workbook_xlsx_xml/`.

## Change workflow

1. Confirm the change is limited to the qualitative midwife tool.
2. Capture live backup payload.
3. Describe whether the change is user-facing or internal only.
4. If user-facing, obtain approval before write.
5. Apply the smallest possible change.
6. Read back the live objects from the API with cache-busting.
7. Manually verify:
   - form title
   - section title
   - the two question labels
   - the presence of two usable response fields
   - no clipping, spillover, or horizontal table scrolling
8. Record the result in the workbook.

## Verification checklist

- Program still has one stage only.
- Stage still has exactly two linked DEs.
- Sort order remains `1, 2`.
- Both DEs remain `LONG_TEXT`.
- No option set is linked.
- No unintended extra DE appears in the form.
- Form CSS still uses the current benchmark: `table-layout: fixed`, `table min-width: 0`, `question column 42%`, `response column 58%`, and full-width response controls with `min-width: 0`.

## Known current observation

The current live form is the benchmark for correct input-field treatment in simple qualitative tools. Re-check the live HTML before every form-related edit and do not rely on browser-cached state.

## Rollback rule

If any change degrades rendering or user comprehension, restore the last captured live payload for this tool before doing further work.
