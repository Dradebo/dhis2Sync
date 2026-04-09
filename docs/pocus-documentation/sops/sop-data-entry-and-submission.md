# SOP: Data Entry and Submission

## Purpose

Standard operating procedure for entering and submitting POCUS data in DHIS2.

## Scope

This SOP applies to routine entry and submission of POCUS data in DHIS2 for:

- tracker tools
- event-based program tools
- aggregate logbook datasets

It is intended for operational users entering or submitting data, not for metadata maintainers changing configuration.

## Responsible Roles

### Data Entrants

- open the correct tool
- enter data in the correct order
- save complete and accurate records
- escalate any structural or logic issue before guessing

### Supervisors

- review completeness and consistency
- support escalation of form, rule, or workflow problems
- confirm reporting-period readiness where aggregate tools are used

### Program / M&E Leads

- review submitted data for operational use
- confirm data-entry expectations with facility teams

## Pre-Entry Checks

Before any record is entered:

1. confirm you are using the correct DHIS2 app or entry path
2. confirm you are in the correct program, stage, or dataset
3. confirm identity or reporting context:
   - patient or respondent identity for patient tools
   - trainee identity and assessment context for tracker tools
   - reporting period and facility context for aggregate tools
4. confirm consent-related questions are handled first where applicable
5. confirm you are not duplicating an existing record for the same encounter, interview, event, or reporting period

## General Entry Rules

- Follow the visible question order as shown in DHIS2.
- Match the paper-tool flow where the form mirrors the paper instrument.
- Keep numeric fields numeric.
- Use coded controls exactly as intended.
- Do not type into fields that are not meant for free text.
- If a field is hidden, treat it as not applicable unless instructed otherwise by the workflow.
- Do not bypass required fields by using placeholder text or incorrect values.

## Tracker Data Entry

### Trainee Progress Tracker

Tracker stages:

- test stage `PKSwRZ8G4B6`
- OSCE stage `ZqHWdbIE9f5`

#### Test Stage Procedure

1. Open the correct trainee event.
2. Select whether the event is `Pre-test` or `Post test`.
3. Confirm only the correct question block is visible.
4. Enter all 10 responses in sequence.
5. Review all visible answers before saving.

Rules:

- do not mix pre-test and post-test responses in one event
- do not skip visible questions unless the workflow explicitly permits it

#### OSCE Stage Procedure

1. Open the correct OSCE event.
2. Score rubric rows in displayed order.
3. Enter section comments where available.
4. Enter final comments where applicable.
5. Review the full rubric before saving.

Rules:

- score each visible row
- do not leave visible comment sections incomplete if comments are required locally by workflow
- save only after confirming all visible score fields are complete

## Event Program Data Entry

### Individual Patient Data Collection Form

1. Enter patient record and demographic items first.
2. Enter pregnancy history in sequence.
3. Answer the pregnancy-related ultrasound question before ultrasound follow-up items.
4. Complete ultrasound-related sub-items only when the branch is applicable and documented.
5. Complete delivery outcomes in order.

Rules:

- if ultrasound involvement is `No`, do not force entry into hidden follow-up fields
- if prior-pregnancy branches are hidden, do not enter substitute text elsewhere

### Quantitative Patient Survey

1. Complete consent and respondent profile.
2. Complete prior pregnancy and ultrasound history only where applicable.
3. Complete current scan experience questions in sequence.
4. Complete satisfaction and recommendation items.

Rules:

- follow the visible branch logic
- if a referral detail field is hidden, do not fill it elsewhere

### Quantitative Midwife Survey

1. Complete background and exposure items.
2. Complete confidence items.
3. Complete current use and management-impact items when shown.
4. Complete barriers and recommendation items.

Rules:

- if `Current POC use frequency` is `Never`, hidden follow-up use fields are not applicable

### Qualitative Surveys

For both qualitative tools:

- capture narrative content faithfully
- do not summarize away meaning
- do not convert narratives into coded interpretations unless the form explicitly asks for coded input

### Course Assessment

- answer every visible question using the provided response scale
- select only one response per question

## Aggregate Data Entry

### Maternity Ward Logbook

1. Confirm reporting period and facility.
2. Enter section totals first.
3. Enter component counts or reasons where required.
4. Review totals for internal consistency before saving.

Rule:

- do not place ultrasound referral details here if they belong in the ultrasound logbook

### Ultrasound Logbook

1. Confirm reporting period and facility.
2. Enter total scans.
3. In the referrals section, enter referral totals by destination in the order shown on the live form:
   referral to hospital, referral to specialist physician at clinic, then referral for additional imaging.
4. In the complications and resulting actions section, use the single compact matrix table and follow the row and
   column labels exactly as shown.
5. Review ANC versus maternity ward context carefully before saving because some values are location-specific and use
   different entry cells.

Rule:

- keep all entries aligned to the same reporting period
- do not move a maternity ward count into an antenatal clinic cell or vice versa, even when the complication label is the same

### Aggregate Tool Troubleshooting

Escalate immediately (do not continue entry) if:

- the aggregate tool loads with missing sections or missing fields that are expected
- the aggregate tool shows a blank or nearly blank custom form
- the Aggregate Data Entry app crashes with a browser runtime error, for example:
  - `TypeError: Cannot read properties of undefined (reading 'id')`

This often indicates a metadata issue (dataset structure links, custom form bindings, or sharing), not a data-entry mistake.

## Save And Submission Process

Before saving:

1. confirm all visible required fields are complete
2. confirm branch-dependent fields have only been completed when visible and applicable
3. recheck totals, counts, and discrete response values
4. confirm the record belongs to the correct tool and context

After saving:

- re-open the record if needed to confirm values persisted
- for aggregate tools, confirm the saved values still match the paper summary or reporting sheet

## Data Quality Checks At Entry Time

The entrant should verify:

- visible questions are answered in the correct sequence
- no hidden branch is being forced
- no obvious mismatch exists between totals and component values
- narrative responses are captured clearly and completely
- coded yes/no or option-set fields are not being replaced with free text

## Escalation Path

Escalate immediately when:

- a visible question is under the wrong branch
- a required field is missing or appears in the wrong place
- a question is clearly out of order
- the wrong form or an outdated-looking form is displayed
- saved data does not persist correctly

Escalation action:

1. stop data entry in the affected record if the issue changes meaning or structure
2. capture a screenshot where possible
3. note the program, stage or dataset, and the affected question
4. notify the metadata or system owner for review
