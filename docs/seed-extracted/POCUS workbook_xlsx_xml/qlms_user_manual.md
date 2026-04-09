# QLMS User Manual

Date: 2026-03-11
Tool: Qualitative Midwife Survey
Program: `POCUS - Qualitative Midwife Survey`
Stage: `POCUS - Qualitative Midwife Survey`
Program UID: `ZAoGcrlSMJ8`
Stage UID: `W59n2jjtC96`

## Purpose

Use this tool to capture open-ended midwife narratives about POCUS impact and lived experience. This is a narrative tool, not a scored survey.

## When to use it

Use this form when a midwife respondent is providing qualitative feedback rather than numeric ratings.

## Current live questions

1. `Could you provide a story of when using POCUS changed the clinical outcome for a patient?`
2. `In your own words, what has your experience with POCUS been like so far?`

## Current live layout benchmark

- The tool is a two-column table with `Question` on the left and `Response` on the right.
- The table should fit the visible form container without horizontal scrolling.
- The question column is adapted to wrap and yield space to the response column.
- The response controls should fit fully within the visible response column on first render.
- Treat clipping, squeeze, spillover, or progressive reveal while typing as a rendering defect.

## Data entry rules

- Enter the respondent's answer in plain language with minimal editing.
- Preserve key details, sequence, and clinical context.
- Do not summarize aggressively or reduce the narrative to keywords only.
- If the respondent gives a short answer, enter it as given.
- If the respondent refuses to answer a question, leave the field blank unless the site decides to use a standard refusal phrase.

## Recommended entry workflow

1. Confirm you are in the `Qualitative Midwife Survey` tool and not the quantitative survey.
2. Read question 1 exactly as written.
3. Enter the full response in the first response field.
4. Read question 2 exactly as written.
5. Enter the full response in the second response field.
6. Review for obvious typing omissions only.
7. Save the record.

## Quality checks before save

- Confirm there are only two narrative answers in the record.
- Confirm question 1 contains the clinical-outcome story if one was given.
- Confirm question 2 contains the broader experience narrative.
- Confirm text was not accidentally pasted into the wrong field.
- Confirm the response field is fully visible without requiring horizontal table scrolling.

## Common mistakes

- Entering a summary instead of the respondent's narrative.
- Reversing question 1 and question 2 responses.
- Using the quantitative midwife survey by mistake.
- Adding interpretation or sentiment labels into the narrative text field.

## Escalation

Escalate if:
- question text in DHIS2 does not match the intended paper or agreed tool wording
- an extra field appears
- a field is missing
- the form layout clips the response field or requires horizontal scrolling to use it
