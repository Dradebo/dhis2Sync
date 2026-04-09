# SOP: Data Quality Review and Approval

## Purpose

Standard operating procedure for reviewing data quality and approving submitted records.

## Scope

This SOP applies to review and approval of POCUS data after entry for:

- tracker events
- event-program records
- aggregate dataset submissions

It covers operational review for completeness, consistency, and workflow correctness. It does not cover metadata editing or system configuration changes.

## Responsible Roles

### Data Entrants

- complete data entry accurately
- respond to correction requests
- correct records when review identifies entry issues

### Supervisors Or Designated Reviewers

- perform first-line quality review
- identify incomplete, inconsistent, or misfiled records
- approve records that meet minimum quality expectations
- escalate structural system issues

### Program / M&E Leads

- review higher-level data quality trends
- resolve repeated workflow issues
- support decisions when discrepancies cannot be resolved at facility level

## Review Cadence

### Tracker And Event Programs

- review new or updated records as close to entry time as operationally feasible
- prioritize same-day or next-day review where the workflow is active and time-sensitive

### Aggregate Datasets

- review each reporting-period submission before it is treated as final for reporting
- complete review before downstream reporting deadlines

### Ongoing Quality Rhythm

- routine spot checks during active data-entry periods
- periodic trend review for recurring errors or branch misuse

## Core Quality Checks

Reviewers should verify the following:

### Record Context

- correct program, stage, or dataset was used
- correct patient, respondent, trainee, or reporting-period context is present
- no obvious duplicate record exists for the same encounter or period

### Completeness

- all visible required fields are complete
- branch-dependent fields are completed only when applicable
- narrative fields are not left blank where the workflow clearly requires narrative capture

### Logical Consistency

- branch answers match the fields shown and completed
- counts and totals do not obviously conflict with component values
- coded yes/no or option responses are used correctly
- qualitative narrative fields are not being misused to compensate for missing coded answers

### Workflow Consistency

- question flow matches the intended tool structure
- no major section appears out of order
- no visible stale or obviously wrong form layout is being used

## Tool-Specific Review Focus

### Tracker Review

#### Test Stage

- confirm the event type is correctly set to `Pre-test` or `Post test`
- confirm only the matching question block was completed
- confirm all visible test questions were answered

#### OSCE Stage

- confirm all visible rubric rows were scored
- confirm section comments and final comments are completed where expected
- confirm no major rubric row was skipped

### IPDCF Review

- confirm pregnancy-related ultrasound branching is correct
- confirm ultrasound follow-up items were completed only when applicable
- confirm delivery outcomes and history fields are internally coherent

### Quantitative Survey Review

- confirm branch-dependent follow-up fields match the selected responses
- confirm satisfaction and recommendation items were entered using the coded options
- confirm no hidden branch appears to have been bypassed with substitute text

### Qualitative Survey Review

- confirm narrative responses are present where expected
- confirm narratives appear meaningful and not reduced to shorthand fragments

### Aggregate Logbook Review

- confirm the reporting period is correct
- confirm totals and component values are internally consistent
- confirm entries belong to the correct dataset and not a related tool

## Discrepancy Handling

When a discrepancy is found:

1. classify the issue:
   - entry omission
   - branch misuse
   - duplicate record
   - context mismatch
   - structural form issue
2. determine whether the issue can be corrected safely by the data entrant
3. return the record for correction when the issue is entry-related
4. escalate immediately when the issue is structural or system-driven

Examples requiring correction:

- a visible required field is blank
- a hidden-branch field appears to have been entered in the wrong place
- a total clearly conflicts with its components

Examples requiring escalation:

- the form is rendering out of order
- the wrong branch fields are visible
- required fields are missing from the layout
- saved values do not persist correctly

## Approval Process

A record or submission may be approved when:

- the correct tool and context were used
- visible required fields are complete
- branch logic is consistent
- totals and counts are plausible
- no unresolved structural issue remains

Approval steps:

1. perform the quality checks above
2. document any correction requested before approval
3. confirm the corrected version now passes review
4. mark or treat the record as approved according to the local workflow

For aggregate submissions:

- approve only after the reporting-period totals are confirmed ready for reporting use

## Escalation Path

Escalate to the metadata or system owner when:

- a question appears under the wrong branch
- the form layout is visibly stale or broken
- required fields are missing from the rendered form
- repeated review failures indicate a workflow or training problem
- system behavior prevents reliable approval

Escalation action:

1. capture a screenshot where possible
2. record the affected program, stage, or dataset
3. describe the issue briefly and concretely
4. pause approval for the affected record or submission until the issue is resolved

## Approval Boundary

- Approval should never be used to ignore a known structural defect.
- If the defect changes the meaning, completeness, or reliability of the record, approval must be paused until corrected or formally cleared by the responsible lead.
