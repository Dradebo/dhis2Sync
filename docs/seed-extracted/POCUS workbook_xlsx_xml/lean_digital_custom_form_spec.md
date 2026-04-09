# POCUS Lean Digital Custom Form Spec

Date: 2026-03-05
Instance: `https://dev-dhis2.seedglobalhealth.org`

## 1) Confirmed Decisions

- Implementation mode: `lean digital`
- `dataElement code` may remain blank.
- Two event programs now have org units assigned to match the other deployed POCUS programs:
- `qd0vN0vV8G1` (POCUS - Quantitative Midwife Survey): `46` OUs
- `fkKwvjpL9lL` (POCUS - Quantitative Patient Survey): `46` OUs

## 2) DHIS2 Custom Form Principles (Lean)

- Keep one question concept per input control where possible.
- Group fields with `programStageSections` or `dataSet sections` by interview flow, not by metadata type.
- Keep wording close to the original tool prompt but remove paper-only instructions.
- Use option sets for fixed responses and avoid free text when a coded option captures intent.
- Use free text only for “Other, specify” and narrative questions.
- Use program rules for conditional visibility and mandatory checks.
- Minimize hidden complexity: avoid deep nested branching in UI.

## 3) Question Formatting Clues from Original Tools

Observed from the source forms:
- Pattern A: single-select MCQ with explicit ordinal options (Yes/No/Don’t know, 1-5 Likert, frequency scales).
- Pattern B: matrix blocks where each row is conceptually a separate question (confidence, finding frequency).
- Pattern C: numeric counts with conditional breakdowns.
- Pattern D: multi-select checklist with optional “Other” narrative.
- Pattern E: branching prompts (if Yes then capture details).
- Pattern F: long-form narrative capture for qualitative surveys.

Lean-digital translation:
- Convert matrix rows into individual DEs using shared option sets.
- Convert branch sub-questions into hidden-by-default fields revealed by program rules.
- Keep language short in `formName` and section headers; preserve full prompt in help text/description where needed.

## 4) DataSet Requirements (Lean)

### A) `cvbuXhPaoXv` POCUS - Maternity Ward Logbook
Current live DE count: `6`
Required for lean custom form:
- Add dataset sections:
- `Delivery Volumes`
- `Cesarean Summary`
- `Complications and Outcomes`
- Keep existing six DEs as current KPI core.
- Add lightweight validation rule guidance:
- preterm vaginal deliveries should not exceed total vaginal deliveries.
- Keep pre/post intervention handling as workflow convention unless a dedicated phase DE is added.

### B) `kiRLtIkWxiT` POCUS - Ultrasound Logbook
Current live DE count: `14`
Required for lean custom form:
- Add dataset sections:
- `Scan Volume`
- `Referral Outcomes`
- `Intervention Outcomes`
- `Detected Complications Summary`
- Preserve the current 14-DE KPI model (do not expand to full matrix in lean phase).
- Reserve full matrix expansion as phase-2 enhancement.

## 5) Program Requirements (Lean)

### A) Event Programs

1. `sRT2req8SUi` / stage `tT75nSXNpoz` (Individual Patient DCF)
- Keep current 52 DE mapping.
- Add stage sections in interview order:
- `Consent and Demographics`
- `Pregnancy History`
- `Prior Ultrasound Experience`
- `Current Pregnancy and Ultrasound Experience`
- Add key skip logic:
- Referral details visible only when referred.
- Prior pregnancy details visible only when not first pregnancy.
- Concern detail visible only when abnormal concern selected.

2. `qd0vN0vV8G1` / stage `x1b6OtRwhHp` (Quantitative Midwife)
- Add sections:
- `Background and Exposure`
- `Confidence Tasks`
- `Current Use and Management Impact`
- `Findings Frequency`
- `Barriers`
- `Overall Recommendation`
- For barriers: keep checkbox-like behavior with TRUE_ONLY fields + one “Other description” text field.

3. `fkKwvjpL9lL` / stage `u8uTN2UL2cC` (Quantitative Patient)
- Add sections:
- `Consent and Profile`
- `Referral and Obstetric History`
- `Prior Ultrasound Exposure`
- `Today’s Scan Experience`
- `Perception and Satisfaction`
- Add skip logic for referral details, previous pregnancy details, and abnormal finding narratives.

4. `ZAoGcrlSMJ8` / stage `W59n2jjtC96` (Qualitative Midwife)
- Add section `Narrative Responses`.
- Keep both narrative questions as long text, easy full-width controls.

5. `UbTzr1GOEvp` / stage `rEEiNX9vsPu` (Qualitative Patient)
- Add sections:
- `Previous Scan Comparison`
- `Current Experience Narrative`
- Add minimal branch visibility for comparison follow-up prompts.

6. `vIlDkm2XZ47` / stage `IbTUtwOtAv9` (Course Assessment)
- Keep 12 Likert questions in one section `Course Feedback`.
- Ensure explicit numeric or labeled radio options aligned to course sentiment scale.

### B) Tracker Program

7. `l2ID8Y8XC3M` (Trainee Progress Tracker)
- Keep TEA enrollment structure.
- Add stage sections:
- `Pretest`
- `Post-test`
- `OSCE Skills Assessment`
- For OSCE stage, group by competency domain to mirror original rubric flow.

## 6) Lean Build Backlog (Execution Order)

1. Create dataset sections for `cvbuXhPaoXv` and `kiRLtIkWxiT` with current DEs.
2. Create `programStageSections` for all POCUS program stages (9 stages).
3. Apply stage-level field order and section assignment.
4. Implement first-pass program rules for essential skip logic on the three largest event tools:
- individual patient DCF
- quantitative midwife survey
- quantitative patient survey
5. Run metadata QA: section presence, field order, rule trigger checks, and OU assignment consistency.

## 7) Out of Scope for Lean Phase

- Full decomposition of the paper logbook matrixes into all sub-row DEs.
- Advanced scoring logic beyond simple conditional visibility/requiredness.
- Additional indicator redesign not required by data-entry workflows.
