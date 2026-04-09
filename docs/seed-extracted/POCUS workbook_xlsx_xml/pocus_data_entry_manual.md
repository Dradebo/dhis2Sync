# POCUS Data Entry Manual (DHIS2)

Date: 2026-03-11
Audience: Data entry clerks, supervisors, and facility M&E staff.

## General entry rules for all tools

- Answer in the same order as paper prompt sections.
- Keep entries concise, numeric fields numeric, and avoid extra punctuation in integers.
- Required controls are enforced where essential; do not bypass by leaving fields blank.
- Hidden fields are conditional by form logic. If a response branch requires them and nothing appears, the question is not applicable.
- Use one record per patient/assessment as defined in the tool heading.

## Consent and identity consistency

- Always confirm patient or respondent identity before entering any stage fields.
- For patient tools, confirm consent marker and refusal notes before moving to clinical history.
- For trainee tools, verify facility, cadre, and exam session context before starting.

## Stage-level operator flow

### POCUS - Quantitative Midwife Survey

- `Section: Background and Exposure`
  - Enter years worked and prior exposure first.
  - If a respondent says they use POCUS `Never`, follow-up fields for findings frequency and management change are hidden and skipped.
- `Section: Confidence Tasks`
  - Capture each skill confidence score in order.
- `Section: Current Use and Management Impact`
  - Continue only for applicable responses.

### POCUS - Quantitative Patient Survey

- `Section: Consent and Profile`
  - Capture consent, age, village, and referral origin early.
- `Section: Prior Pregnancy and Ultrasound History`
  - Fill all obstetric history only if the branch is shown.
- `Section: Today's Scan Experience`
  - Enter concern and anxiety items in sequence.
- `Section: Perception and Satisfaction`
  - Answer all satisfaction/feedback questions as given.

### POCUS - Individual Patient Data Collection Form

- `Consent and Demographics`
  - Enter study number, interviewer ID, and age first.
- `Pregnancy History`
  - Include parity, number of prior vaginal and cesarean births.
  - If this is the first pregnancy, prior-history subsections are hidden by rule.
- `Prior Ultrasound Experience`
  - Capture prior scans and referral details only when referral applies.
- `Current Pregnancy and Scan`
  - Enter delivery outcome and complication capture in order.
- `Delivery section`
  - Record delivery mode and major outcomes as discrete values.

### Qualitative Midwife Survey

- The two narrative prompts are long-text heavy.
- Enter full text exactly from respondent narrative in plain language.
- Avoid shorthand that could remove key context.

### Qualitative Patient Survey

- Ask first ultrasound question first, then any scan comparison follow-up only when applicable.
- If the follow-up block is not visible, do not force narrative text.
- Record emotional and comprehension items as captured.

### Pre-test and Post-test

- Enter all responses in sequence.
- These use fixed question order and are scored centrally; do not reorder.

### OSCE Evaluation

- Capture rubric items by row order.
- Continue scoring all listed skills even when some are familiar.
- Confirm final OSCE score and pass/fail status before saving.

### Trainee Progress Tracker

- Enter each event stage in order: pre-test, OSCE, post-test.
- Keep one trainee timeline per event.

### Maternity Ward Logbook

- Enter totals at the section level first.
- Then add component reason counts where present.
- Do not enter referral or scan details; these belong to ultrasound logbook.

### Ultrasound Logbook

- Enter total scans, referrals by destination, and intervention outcomes.
- Fill complication totals and sub-categories consistently with same reporting period.
- Keep location scope (ANC vs maternity) aligned with the period totals.

## Conditional logic reminders

- If field stays hidden after a branch answer, do not treat it as missing.
- If a branch field is visible, it is required unless explicitly noted optional.

## Quality checks before save

1. Confirm section headings and question sequence match paper flow.
2. Confirm skip-dependent fields are completed only when visible.
3. Re-read numeric summaries (totals) against component counts.
4. Save only after all visible required fields are complete.

## Escalation path

- If a question appears out of order in DHIS2, screenshot current form and notify metadata owner before proceeding.
- If a required field appears for the wrong branch, pause entry and confirm current program rules.
