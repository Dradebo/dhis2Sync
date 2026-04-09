# POCUS User Manual

## Related Documents

Use this manual with the following supporting documents:

- `docs/pocus-documentation/sops/sop-data-entry-and-submission.md` for standard operating steps
- `docs/pocus-documentation/sops/sop-data-quality-review-and-approval.md` for review and approval expectations
- `docs/pocus-documentation/indicator-reference.md` for interpretation of outputs

## Purpose

User-facing guide for system navigation, data entry, validation, and reporting use within the current POCUS DHIS2 configuration.

## Audience

- data entry clerks
- supervisors
- facility M&E staff
- program staff who review indicator and dashboard outputs

## System Overview

The POCUS DHIS2 configuration currently includes:

- `7` programs
- `2` datasets
- tracker workflows for trainee progress
- event-style tools for survey and patient record capture
- aggregate logbooks for facility totals

Main tool groups:

- **Tracker**
  - trainee progress tracker
  - pre-test / post-test
  - OSCE evaluation
- **Event programs**
  - course assessment
  - individual patient data collection form
  - qualitative patient survey
  - qualitative midwife survey
  - quantitative patient survey
  - quantitative midwife survey
- **Aggregate datasets**
  - maternity ward logbook
  - ultrasound logbook

## User Roles And Access

### Data Entrants

- create and update records in assigned tools
- follow the visible question order exactly
- do not alter metadata, layouts, or indicator definitions

### Supervisors And M&E Leads

- review completeness and consistency
- monitor data quality issues
- interpret indicators and approved reporting outputs
- escalate structural system problems

### Metadata Maintainers

- manage forms, rules, indicators, and workbook alignment
- this manual is not the operating guide for those changes
- technical script documentation is in `docs/pocus-documentation/tools/README.md`

## General Navigation

Use DHIS2 according to the tool type:

- **Tracker Capture**
  - for trainee progress tracker events and enrollment history
- **Event capture**
  - for standalone program tools such as surveys and IPDCF
- **Aggregate data entry**
  - for logbook datasets
- **Analytics / Dashboards**
  - for indicator review and reporting

Before entering data:

1. confirm you are in the correct program or dataset
2. confirm the reporting context or respondent context
3. confirm the record belongs to the correct patient, trainee, or reporting period

## General Data Entry Rules

- Follow the paper-tool question order as shown in DHIS2.
- Enter one record per interview, patient record, assessment, or reporting period as intended by the tool.
- Keep numeric fields numeric.
- Do not enter text into fields intended for coded yes/no or option responses.
- Complete all visible required fields before saving.
- If a branch-dependent field is hidden, treat it as not applicable.
- If a field appears out of order or clearly under the wrong branch, stop and escalate.

## Tool Workflows

### Trainee Progress Tracker

Use for:

- trainee assessment workflow across test and OSCE events

Stages:

- `PKSwRZ8G4B6` test stage
- `ZqHWdbIE9f5` OSCE stage

#### Test stage

- Choose whether the event is `Pre-test` or `Post test`.
- Only the relevant question block should appear.
- Answer all 10 questions in sequence.
- Save after confirming all visible responses are completed.

#### OSCE stage

- Score each rubric row in order.
- Enter section comments where provided.
- Enter final comments before save when applicable.
- Review the rubric for completeness before saving.

### Individual Patient Data Collection Form

Use for:

- structured abstraction of the patient record and pregnancy-related findings

Key workflow:

1. complete patient record and demographics first
2. complete pregnancy history
3. answer the pregnancy-related ultrasound question before follow-up items
4. complete ultrasound complication rows only when documented and applicable
5. complete delivery outcomes in order

Important behavior:

- ultrasound follow-up fields hide until question `9` indicates ultrasound involvement
- previous-pregnancy detail branches depend on earlier responses

### Quantitative Patient Survey

Use for:

- structured patient experience and satisfaction capture

Key workflow:

1. complete consent and profile questions
2. complete prior pregnancy and prior ultrasound history when applicable
3. complete today’s scan experience
4. complete perception and satisfaction items

Important behavior:

- previous-pregnancy fields hide when first pregnancy is `Yes`
- referral detail hides when referral is `No`
- harm/anxiety follow-up fields depend on the preceding answer

### Quantitative Midwife Survey

Use for:

- structured midwife experience, confidence, and POCUS-use capture

Key workflow:

1. complete background and exposure items
2. complete confidence items
3. complete current-use and management-impact items when applicable
4. complete barrier and recommendation items

Important behavior:

- some current-use follow-up fields hide when current use is `Never`

### Qualitative Patient Survey

Use for:

- narrative capture of the patient’s ultrasound experience

Key workflow:

1. ask whether this was the first ultrasound of the pregnancy
2. continue comparison prompts only when applicable
3. capture narrative text faithfully
4. do not summarize away meaning

### Qualitative Midwife Survey

Use for:

- narrative capture of provider experience and outcome stories

Key workflow:

- enter narrative responses exactly and clearly
- avoid shorthand that loses context

### Course Assessment

Use for:

- trainee course feedback using a fixed response scale

Key workflow:

- answer all questions using the 5-point scale provided
- select exactly one response for each question

### Maternity Ward Logbook

Use for:

- aggregate reporting of ward totals and delivery-related counts

Key workflow:

1. enter the section totals
2. enter component reason counts where required
3. review totals before save

### Ultrasound Logbook

Use for:

- aggregate reporting of scans, referrals, and intervention outcomes

Key workflow:

1. enter total scans for the reporting period
2. enter referral totals by destination
3. enter intervention and complication outcomes
4. keep the reporting period consistent across all fields

## Validation And Error Handling

Before saving any record:

1. confirm all visible required fields are complete
2. confirm branch logic makes sense for the path taken
3. recheck numeric totals and counts
4. confirm you are not entering information into a hidden or not-applicable branch

If something is wrong:

- **Wrong branch behavior**
  - stop and confirm the earlier answer
- **Question out of order**
  - screenshot the form and escalate
- **Field missing or invisible when it should be shown**
  - do not guess; escalate
- **Images, labels, or prompts look outdated**
  - refresh once, then escalate if still wrong

## Dashboard Access And Interpretation

Current state:

- dashboard guidance in this manual reflects the current private dashboard package and should be updated again when broader dashboard sharing is approved

When using dashboards:

- confirm the reporting period first
- confirm the program or tool context
- interpret count indicators as event or record counts unless documented otherwise
- interpret mean and percentage indicators in the context of their underlying tool logic

## Troubleshooting

### If a field is hidden

- Hidden usually means not applicable based on previous answers.
- Do not force entry into a hidden branch.

### If a form looks stale

- refresh the browser
- reopen the record
- if the issue persists, notify the metadata maintainer

### If indicator values seem wrong

- check whether data entry is complete for the relevant period or event set
- check whether you are looking at the correct tool
- escalate for indicator validation if the issue persists

### If the wrong tool is open

- stop immediately
- return to the correct program or dataset
- do not continue entering data in the wrong tool

## Escalation Path

Escalate to the metadata or system owner when:

- a question appears under the wrong branch
- required fields are missing
- a form is visibly broken
- indicators appear inconsistent with entered data
- dashboard outputs do not match expected program logic
