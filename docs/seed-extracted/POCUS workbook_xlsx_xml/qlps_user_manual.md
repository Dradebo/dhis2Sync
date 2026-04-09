# QLPS User Manual

Date: 2026-03-11
Tool: Qualitative Patient Survey
Program: `POCUS - Qualitative Patient Survey`
Stage: `POCUS - Qualitative Patient Survey`
Program UID: `UbTzr1GOEvp`
Stage UID: `rEEiNX9vsPu`

## Purpose

Use this tool to capture a patient's verbal experience of an obstetric POCUS encounter. This is a qualitative interview tool, not a scored survey.

## When to use it

Use this form when the patient is being interviewed verbally after the ultrasound encounter and the data entrant is recording the patient's answers.

## Current live question structure

The tool has `2` top-level questions.

1. `Was today’s ultrasound exam your first ultrasound of this current pregnancy?`
   - `i)` `Did you notice any differences between this ultrasound scan and the previous scan?`
   - `a)` `If yes, how did this ultrasound scan compare with your previous ultrasound scan?`
   - `b)` `Do you prefer one over the other?`
   - `If yes, why?`
2. `How did you feel when you were able to see your baby with the ultrasound?`

## Current live layout benchmark

- The tool renders actual entry fields, not bare tokens.
- The tool uses the no-scroll two-column layout benchmark from QLMS.
- The nested prompts under question `1` are intentionally more visible than before and should not appear faint or awkward beside the top-level questions.
- Response controls should fit fully within the visible response column on first render.

## Data entry rules

- Read the top-level question and its subordinate prompts as written.
- Treat the comparison prompts as part of question `1`, not as separate main questions.
- Record yes/no answers in the coded response controls.
- Record the patient's narrative faithfully in the long-text response fields.
- Do not summarize aggressively or combine answers across fields.

## Recommended entry workflow

1. Confirm the patient consent process has already been completed.
2. Ask question `1`.
3. Record whether this was the first ultrasound of the current pregnancy.
4. If relevant, continue through the comparison prompts nested under question `1`.
5. Record the narrative comparison and preference explanation in their matching fields.
6. Ask question `2`.
7. Record the patient's narrative reaction to seeing the baby with ultrasound.
8. Review the record before saving.

## Quality checks before save

- Confirm the tool visually presents `2` main questions only.
- Confirm the comparison prompts appear nested under question `1`.
- Confirm question `2` is clearly separate from question `1`.
- Confirm entry fields are visible for all six responses.
- Confirm no horizontal scrolling is needed to use the form.

## Live skip logic

- If question `1` is `Yes`, the previous-scan follow-up prompts should hide.
- If the scan-difference question is `No`, the detailed comparison and preference prompts should hide.
- If the preference question is `No`, the `If yes, why?` field should hide.

## How hide/show behaves

- DHIS2 program rules natively target fields and sections, not arbitrary custom-form rows.
- In this tool, the intended behavior is that the follow-up response fields hide based on the answers above them.
- If a follow-up label remains visible while its response field is hidden, treat that as a form-rendering limitation rather than a data-entry instruction change.
- In that case, continue using the logic below:
  - if question `1` is `Yes`, ignore the previous-scan follow-up prompts
  - if the scan-difference question is `No`, ignore the detailed comparison and preference prompts
  - if the preference question is `No`, ignore the `If yes, why?` prompt
- If the visible labels create confusion for data entrants, escalate for form-structure review so the affected prompts can be grouped into hideable sections rather than relying on row-level behavior.
