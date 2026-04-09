# POCUS Training Manual

## Purpose

This manual supports onboarding and refresher training for POCUS program users, data managers, and technical support staff working in the DHIS2 configuration delivered for Seed Global Health.

The manual is designed for operational training, not metadata development. It focuses on how users should enter data, review quality, interpret indicators, and escalate issues.

## Training Objectives

By the end of training, participants should be able to:

- explain the purpose of each POCUS data collection workflow
- navigate to the correct DHIS2 app for each task
- enter tracker, event, and aggregate data correctly
- identify and correct common data-entry mistakes
- review indicator outputs and understand their limitations
- describe the current dashboard status and reporting pathway
- escalate system, metadata, and data-quality issues appropriately

## Audience

### Program Users

Primary users include trainers, supervisors, mentors, and data entry staff responsible for entering or reviewing POCUS data.

Program-user training should emphasize:

- choosing the correct program or dataset
- completing forms in the intended order
- saving records cleanly
- checking for missing or inconsistent entries
- understanding what to do when the form does not match expectations

### Data Managers

Data managers need deeper understanding of indicator interpretation, reconciliation, validation, and approval workflows.

Data-manager training should emphasize:

- routine review cadence
- discrepancy handling
- indicator validation
- workbook-to-live consistency checks
- escalation boundaries for metadata problems

### Technical Support Staff

Technical support staff need familiarity with metadata structure, available repair scripts, backup expectations, and change-control guardrails.

Technical training should emphasize:

- source-of-truth documents
- tooling sequence and failure modes
- protected surfaces in live DHIS2 metadata
- sharing preservation and post-change verification

## Prerequisites

Participants should have:

- valid DHIS2 credentials
- access to the relevant org units, programs, or datasets
- familiarity with the POCUS workflow they support
- access to the user manual and applicable SOPs in `docs/pocus-documentation/`

For technical staff, the following are also required:

- repository access
- command-line access to the tooling environment
- understanding of live-metadata guardrails

## Training Format

A practical training structure is recommended:

- orientation session for all users
- workflow-specific hands-on exercises
- role-specific breakout sessions
- refresher training after early field use
- issue review and lessons-learned session after first reporting cycle

Training should use the approved training or QA environment when possible and should avoid unapproved live metadata edits during demonstrations.

## Recommended Training Agenda

### Session 1: System Overview

Topics:

- purpose of the POCUS DHIS2 implementation
- distinction between tracker, event, and aggregate workflows
- where each instrument is captured
- current reporting and dashboard status

Expected outcome:

- participants can identify which workflow applies to each POCUS form or reporting need

### Session 2: Navigation and Access

Topics:

- logging in
- selecting org units and periods
- moving between Capture, Event Capture, Data Entry, Analytics, and Maintenance apps
- role-based access limits

Expected outcome:

- participants can reach the correct app and location for assigned work

### Session 3: Data Entry Workflows

Topics:

- tracker pre-test and post-test entry
- tracker OSCE entry and comments
- IPDCF event capture
- quantitative patient and midwife survey entry
- qualitative and aggregate workflows where applicable

Expected outcome:

- participants can complete a record without skipping required steps

### Session 4: Data Quality and Review

Topics:

- common entry errors
- completeness checks
- consistency checks
- duplicate detection
- when to correct data versus when to escalate

Expected outcome:

- participants can perform first-line quality review before submission or approval

### Session 5: Indicators and Reporting

Topics:

- where indicator values come from
- difference between counts, percentages, and means
- current improvement-model behavior in tracker and its data requirements
- how to validate unexpected values
- current reporting approach and the live private dashboard layer

Expected outcome:

- participants can interpret outputs without overclaiming unsupported analytics

### Session 6: Troubleshooting and Escalation

Topics:

- form not rendering as expected
- comments or indicators not appearing
- stale browser cache behavior
- metadata issues versus user-data issues
- who approves live metadata changes

Expected outcome:

- participants know the escalation path and do not attempt unsafe workarounds

## Practical Exercises

Training should include live or simulated exercises.

### Exercise 1: Tracker Test Workflow

Participants should:

- open the tracker program in Capture
- locate the merged test stage
- enter a mock pre-test or post-test record
- confirm selector behavior and question completion
- save the event and re-open it for verification

Checks:

- correct stage selected
- no blank required responses
- no accidental duplicate entry

### Exercise 2: OSCE Workflow

Participants should:

- open the OSCE stage
- complete rubric fields
- enter section comments and final comments where applicable
- save and confirm values persist

Checks:

- comments appear in the form
- rubric values save correctly
- event re-opens with expected values

### Exercise 3: Event Program Workflow

Participants should:

- open the IPDCF or quantitative survey program
- complete one full event
- verify option selection and numeric entry rules
- save and review for completeness

Checks:

- correct org unit and date used
- values align with the source tool
- no invalid text entered in numeric fields

### Exercise 4: Aggregate Entry Workflow

Participants should:

- open the relevant dataset in the Data Entry app
- select org unit and period
- enter sample values
- save and verify completion

Checks:

- values entered in the correct period
- all required cells reviewed before save
- submission or approval rules followed locally

### Exercise 5: Indicator Validation

Participants should:

- review one indicator output
- identify its source data elements or program fields
- explain whether the result is a count, percentage, or mean
- note any caveats or known limitations

Checks:

- interpretation is consistent with `docs/pocus-documentation/indicator-reference.md`
- unsupported conclusions are avoided

## Facilitator Notes

Facilitators should:

- use the user manual as the baseline reference
- use SOPs to reinforce operational sequence and controls
- demonstrate one workflow at a time
- avoid mixing metadata administration with end-user training unless the audience is technical
- call out current system limitations explicitly, especially around dashboard sharing scope and the need for real completed pre/post data before improvement tiles populate

Facilitators should also warn participants that browser cache can cause stale rendering after form updates. A hard refresh should be part of troubleshooting demonstrations.

## Training Materials

The training package should include:

- `docs/pocus-documentation/user-manual.md`
- `docs/pocus-documentation/indicator-reference.md`
- `docs/pocus-documentation/sops/sop-data-entry-and-submission.md`
- `docs/pocus-documentation/sops/sop-data-quality-review-and-approval.md`
- `docs/pocus-documentation/sops/sop-indicator-calculation-and-reporting.md`
- `docs/pocus-documentation/sops/sop-dashboard-access-and-use.md`

If screenshots or slides are prepared later, they should reflect the approved current system state and should be reviewed before use.

## Training Delivery Recommendations

A practical rollout sequence is:

1. train core technical and data-management staff first
2. validate the training examples against the approved training or QA environment
3. train program users by workflow group
4. run refresher training after initial use
5. update materials when dashboard sharing, reporting design, or improvement-data availability changes

## Feedback and Follow-Up

Each training session should capture:

- participant role
- workflows covered
- questions raised
- issues found during exercises
- follow-up actions required

Feedback should be used to update:

- the user manual where instructions are unclear
- SOPs where operational decisions need tighter control
- technical maintenance documentation where recurring support issues appear
