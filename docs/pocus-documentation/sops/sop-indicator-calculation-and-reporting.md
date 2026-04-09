# SOP: Indicator Calculation and Reporting

## Purpose

Standard operating procedure for validating indicator logic, reviewing outputs, and reporting indicator results.

## Scope

This SOP applies to the calculation, validation, review, and reporting of POCUS indicators in DHIS2, including:

- tracker program indicators
- IPDCF program indicators
- quantitative survey program indicators
- aggregate indicators where currently implemented

It covers operational reporting use. It does not authorize metadata edits by itself.

## Responsible Roles

### M&E / Reporting Leads

- review indicator outputs
- confirm reporting-period interpretation
- escalate calculation or logic concerns

### Supervisors / Reviewers

- check whether source data quality is sufficient for reporting
- flag unexpected shifts or inconsistent outputs

### Metadata / System Maintainers

- validate indicator definitions and live metadata readback
- repair broken indicator objects when approved

## Source Programs And Datasets

### Program Indicators

- `POC Trainee Progress Tracker` `l2ID8Y8XC3M`
- `POC - Individual Patient Data Collection Form` `sRT2req8SUi`
- `POC - Quantitative Patient Survey` `fkKwvjpL9lL`
- `POC - Quantitative Midwife Survey` `qd0vN0vV8G1`

### Aggregate Indicator Context

- current classic indicators are primarily associated with ultrasound and maternity logbook structures
- aggregate denominator logic remains less mature than the tracker and survey program-indicator layer

Reference:

- `docs/pocus-documentation/indicator-reference.md`

## Indicator Validation Steps

Before using indicators for reporting:

1. confirm the indicator exists on the live instance
2. confirm the source program or dataset is correct
3. confirm `expression` and `filter` read back correctly
4. confirm the indicator object still contains critical fields after any recent metadata update
5. confirm upstream data-entry workflows are functioning correctly

### Additional Validation For Tracker Indicators

- confirm tracker test selector logic is functioning
- confirm OSCE score fields are present and usable
- confirm `displayInForm = true` only as a visibility aid, not as proof of correct analytics behavior

### Additional Validation For Survey Indicators

- confirm coded response options remain stable
- confirm branch logic is not suppressing required source fields incorrectly

### Additional Validation For Aggregate Indicators

- confirm numerator and denominator fields are both populated for the same reporting period
- confirm denominator quality before reporting rates
- confirm the aggregate dataset structure is intact:
  - dataset has expected `dataSetElements`
  - dataset `sections` exist and each section has the expected `dataElements`
  - the Aggregate Data Entry app loads the form without runtime errors

If aggregate indicators unexpectedly go to zero after a metadata update, treat this as a possible dataset-structure or
custom-form regression (not automatically a data problem). A common symptom of broken structure is the Aggregate Data
Entry app error:

- `TypeError: Cannot read properties of undefined (reading 'id')`

Metadata maintainers should validate by API readback and snapshot artifacts before reporting.

## Calculation Review Rules

### Count Indicators

- interpret as event counts, record counts, or flagged-record counts
- confirm the denominator is not being assumed where none exists

### Mean Indicators

- verify the source field is numeric or the score expression is numerically valid
- confirm outlier values do not reflect data-entry error

### Percentage Indicators

- confirm whether the indicator is:
  - a program-indicator event-level computed percentage, or
  - a classic numerator/denominator indicator
- do not present the two as interchangeable without clarification

## Reporting Cadence

### Routine Reporting

- review indicators according to the reporting cycle in use for the program
- do not publish indicator outputs until source data for the period is reasonably complete

### Pre-Report Validation

Before any formal reporting run:

1. confirm data entry for the reporting period is substantially complete
2. confirm recent metadata changes have been validated
3. confirm no known unresolved indicator regression exists
4. confirm dashboard or analytics filters match the intended scope

## Interpretation And Reporting Notes

- Tracker test indicators should be separated by event type:
  - pre-test
  - post-test
- OSCE indicators should be interpreted as rubric-based performance metrics, not general training outcomes in isolation
- IPDCF indicators are reviewed-record metrics, not population rates
- Survey indicators often represent selected coded response states, not full sentiment distributions
- Aggregate logbook indicators should be interpreted cautiously when denominator quality is incomplete

## Known Constraints

- Tracker pre/post improvement is implemented through score-summary attributes and enrollment-level indicators, but useful output depends on real completed pre-test and post-test data being present for sync
- Likert-coded survey data limits more advanced mean-style interpretation
- Some older indicator objects may not carry a populated `code`
- Browser visibility of indicators and analytics correctness are separate checks
- Aggregate indicator reliability depends on intact dataset structure and correct custom-form bindings; partial metadata imports can wipe dataset structure or sharing and make aggregate reporting appear empty

## Issue Handling

When an indicator output appears wrong:

1. determine whether the issue is likely:
   - source data quality
   - branch/data-entry behavior
   - period/filter misuse
   - metadata logic
   - dashboard interpretation
2. check whether the live indicator definition reads back correctly
3. compare the output against recent known-good behavior or accountability artifacts
4. pause reporting for the affected metric if reliability is uncertain

Examples:

- if counts are unexpectedly zero, confirm source events exist and filters match
- if a tracker indicator disappears from Capture, do not assume the analytical object is broken without API readback
- if a percentage shifts abruptly after a metadata update, confirm the indicator body was not partially overwritten

## Escalation Path

Escalate to the metadata or system owner when:

- indicator readback is missing required fields
- expression or filter logic appears broken
- an indicator changed unexpectedly after a metadata update
- source fields no longer align with the indicator definition
- reporting cannot proceed with confidence

Escalation action:

1. record the indicator name and UID
2. record the reporting period and view used
3. capture the observed issue and expected behavior
4. attach relevant artifact paths where available

## Reporting Boundary

- Do not publish or circulate indicator outputs that are known to be structurally unreliable.
- When indicator reliability is uncertain, report the limitation explicitly or pause use of the affected metric until validated.

## Operational References

- `docs/pocus-documentation/indicator-reference.md`
- `docs/seed-pocus-program-rules-indicators.md`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_final_leg_repair_accountability_2026-03-13T08-50-49Z.json`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/poc_live_indicator_audit_2026-03-11T13-53-36Z.md`
- `pocus_live_snapshot.py` (read-only live snapshot)
- `pocus_restore_aggregate_datasets_from_backup.py` (dataset structure recovery helper)
