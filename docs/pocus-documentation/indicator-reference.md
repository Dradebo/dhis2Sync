# POCUS Indicator Reference

## Related Documents

Use this reference with:

- `docs/pocus-documentation/user-manual.md` for end-user workflow context
- `docs/pocus-documentation/sops/sop-indicator-calculation-and-reporting.md` for review and reporting procedure
- `docs/pocus-documentation/metadata-workbook-guide.md` for source-of-truth and naming conventions

## Purpose

Reference documentation for program and aggregate indicators, including definitions, logic, and interpretation notes.

## Scope

This document covers the currently implemented POCUS indicator layer in the documented configuration baseline:

- tracker program indicators
- IPDCF program indicators
- quantitative survey program indicators
- aggregate indicator context and limitations

Reference live source:

- `https://dev-dhis2.seedglobalhealth.org`

## Current Indicator Inventory

### Tracker Program Indicators

Program:

- `POC Trainee Progress Tracker`
- program id `l2ID8Y8XC3M`

Live count:

- `10`

Indicators:

- `RylWgYo6hMd` `POC - Tracker - Pre-test submissions`
- `XsoTnbV7ZkL` `POC - Tracker - Pre-test mean score`
- `EzVaz4JrMTd` `POC - Tracker - Pre-test score percentage`
- `eFaQSjgPAqG` `POC - Tracker - Post-test submissions`
- `w7E0US5SSBM` `POC - Tracker - Post-test mean score`
- `Faepk24k5oz` `POC - Tracker - Post-test score percentage`
- `MvqD37wwf64` `POC - Tracker - OSCE evaluation count`
- `hzjIJjzih0w` `POC - Tracker - OSCE mean score`
- `vMPEk6zlD1Z` `POC - Tracker - OSCE score percentage`
- `qxinQdimDYM` `POC - Tracker - OSCE pass rate`

### IPDCF Program Indicators

Program:

- `POC - Individual Patient Data Collection Form`
- program id `sRT2req8SUi`

Live count:

- `11`

Indicators:

- `wjdV3oZS5Nn` `POC - IPDCF - Reviewed records`
- `e0O2uoNxSUt` `POC - IPDCF - Mean scans per reviewed record`
- `v40WzxId3Qy` `POC - IPDCF - Records with ultrasound use`
- `ZmW3f6SGCHD` `POC - IPDCF - Mean prenatal visits`
- `Ru3K1c0pj8J` `POC - IPDCF - Mean previous pregnancies`
- `qcdwtUfzDDW` `POC - IPDCF - Mean previous cesareans`
- `EpTfHeelQ29` `POC - IPDCF - Records with pregnancy-related ultrasound received`
- `onYCCUJGqZk` `POC - IPDCF - Records with gestational diabetes in most recent pregnancy`
- `RZUNH5eoh5J` `POC - IPDCF - Records with placenta previa in most recent pregnancy`
- `AoWAitAsA2F` `POC - IPDCF - Planned cesarean deliveries among reviewed records`
- `ZLtQr6b4anV` `POC - IPDCF - Emergent cesarean deliveries among reviewed records`

### Quantitative Patient Survey Program Indicators

Program:

- `POC - Quantitative Patient Survey`
- program id `fkKwvjpL9lL`

Live count:

- `6`

Indicators:

- `L1xpAEZOQx5` `POC - Quantitative Patient Survey - Response volume`
- `Mwk6i2crYuG` `POC - Quantitative Patient Survey - Procedure explained before scan`
- `ZT9jFYvpPJR` `POC - Quantitative Patient Survey - Very satisfied with ultrasound today`
- `BA88rU1NTKb` `POC - Quantitative Patient Survey - Very satisfied with care today`
- `GldLJ1mrzHg` `POC - Quantitative Patient Survey - Would return for future ultrasound`
- `I9RPKiZhBoC` `POC - Quantitative Patient Survey - Recommend ultrasound likely`

### Quantitative Midwife Survey Program Indicators

Program:

- `POC - Quantitative Midwife Survey`
- program id `qd0vN0vV8G1`

Live count:

- `4`

Indicators:

- `a8MC3iX2bH6` `POC - Quantitative Midwife Survey - Response volume`
- `LrQPtY0B1Kj` `POC - Quantitative Midwife Survey - Current use never`
- `wwngnDidNU1` `POC - Quantitative Midwife Survey - Overall opinion positive`
- `vgEm9JDy1P5` `POC - Quantitative Midwife Survey - Recommend POC very likely`

### Aggregate Indicator Context

- A broader classic indicator layer exists on the instance.
- Earlier audit material referenced:
  - classic indicators in scope: `15`
  - safe program indicators in scope: `15`
- Aggregate denominator design and dashboard presentation remain less mature than the tracker and survey program-indicator layer.

## Indicator Definitions

### Tracker Indicators

#### Submission volume

- **Pre-test submissions**
  - counts events where the selector DE marks `Pre-test`
- **Post-test submissions**
  - counts events where the selector DE marks `Post test`
- **OSCE evaluation count**
  - counts OSCE events with score data present

#### Performance indicators

- **Pre-test mean score**
  - averages correct answers across the 10 pre-test items
- **Pre-test score percentage**
  - converts the pre-test score to a percentage of 10 possible points
- **Post-test mean score**
  - averages correct answers across the 10 post-test items
- **Post-test score percentage**
  - converts the post-test score to a percentage of 10 possible points
- **OSCE mean score**
  - averages the sum of the 13 rubric score fields across events
- **OSCE score percentage**
  - expresses the OSCE score against the 26-point maximum
- **OSCE pass rate**
  - percentage of OSCE events meeting the `70%` pass threshold

### IPDCF Indicators

#### Volume and utilization

- **Reviewed records**
  - counts all IPDCF events
- **Mean scans per reviewed record**
  - averages the number of scans field across records
- **Records with ultrasound use**
  - counts records where the scan-count field is greater than zero
- **Records with pregnancy-related ultrasound received**
  - counts records explicitly marked `Yes` on the ultrasound-received field

#### History and care profile

- **Mean prenatal visits**
  - average recorded prenatal visits
- **Mean previous pregnancies**
  - average previous-pregnancy count
- **Mean previous cesareans**
  - average previous-cesarean count

#### Clinical flags

- **Records with gestational diabetes in most recent pregnancy**
  - counts records with the gestational diabetes field marked true
- **Records with placenta previa in most recent pregnancy**
  - counts records with the placenta previa field marked true
- **Planned cesarean deliveries among reviewed records**
  - counts records with planned cesarean marked true
- **Emergent cesarean deliveries among reviewed records**
  - counts records with emergent cesarean marked true

### Quantitative Patient Survey Indicators

- **Response volume**
  - counts completed survey events
- **Procedure explained before scan**
  - counts events where the respondent confirms the procedure was explained
- **Very satisfied with ultrasound today**
  - counts events in the top satisfaction response category for ultrasound
- **Very satisfied with care today**
  - counts events in the top satisfaction response category for care
- **Would return for future ultrasound**
  - counts events where the respondent would return
- **Recommend ultrasound likely**
  - counts events in the upper recommendation categories

### Quantitative Midwife Survey Indicators

- **Response volume**
  - counts completed survey events
- **Current use never**
  - counts respondents reporting no current use of POC
- **Overall opinion positive**
  - counts respondents in the positive opinion categories
- **Recommend POC very likely**
  - counts respondents at the strongest recommendation level

## Numerator And Denominator Logic

### Program Indicator Pattern

Most implemented indicators here are program indicators with:

- `expression = V{event_count}` for count-based outputs
- `filter` used to narrow the counted event set
- or direct event-field expressions for mean-based outputs

### Mean Indicators

Mean indicators rely on:

- a direct numeric field, or
- a score expression built from multiple event DEs

They do not use a separate denominator field because DHIS2 averages over the qualifying event set.

### Percentage Indicators

Percentage-style program indicators here are usually implemented as:

- calculated event expression returning a percent value
- aggregated using `AVERAGE`

This means they are event-level computed percentages, not classical indicator numerator/denominator fractions.

## Disaggregations

- Current documented program-indicator layer is primarily event-level and not yet documented with an expanded disaggregation matrix.
- Where disaggregation is needed, it should be defined explicitly in analytics or dashboard configuration rather than assumed from indicator structure alone.
- Aggregate indicator disaggregations remain an area for future refinement.

## Data Sources

- **Tracker indicators**
  - source: `POC Trainee Progress Tracker`
  - stages:
    - `PKSwRZ8G4B6`
    - `ZqHWdbIE9f5`
- **IPDCF indicators**
  - source: `POC - Individual Patient Data Collection Form`
  - stage: `tT75nSXNpoz`
- **Quantitative Patient Survey indicators**
  - source: `POC - Quantitative Patient Survey`
  - stage: `u8uTN2UL2cC`
- **Quantitative Midwife Survey indicators**
  - source: `POC - Quantitative Midwife Survey`
  - stage: `x1b6OtRwhHp`

## Validation Approach

For indicator validation:

1. verify the source DEs or selector fields exist live
2. verify the indicator expression and filter read back correctly
3. confirm the indicator object remains intact after any metadata update
4. validate calculations with dummy or known test data where feasible
5. confirm Capture visibility separately when `displayInForm = true` is part of the requirement

Operational references:

- `docs/seed-pocus-program-rules-indicators.md`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/tracker_final_leg_repair_accountability_2026-03-13T08-50-49Z.json`
- `docs/seed-extracted/POCUS workbook_xlsx_xml/poc_live_indicator_audit_2026-03-11T13-53-36Z.json`

## Interpretation Notes

- Count indicators are generally volume or prevalence-in-record indicators, not population rates.
- Mean indicators assume the stored fields are numerically meaningful and consistently entered.
- Tracker performance indicators are best interpreted within their event type:
  - pre-test
  - post-test
  - OSCE
- Survey indicators mostly capture selected positive or negative response states rather than full scale distribution.

## Known Limitations

- Tracker pre/post improvement is now modeled through score-summary tracked entity attributes and enrollment-level program indicators.
- The improvement indicators require usable completed pre-test and post-test event data for each trainee before the new dashboard tiles will show meaningful outputs.
- Likert-coded survey fields constrain more advanced mean-score analytics.
- Aggregate denominator logic remains incomplete for some original ambitions in the logbook tools.
- Browser/Capture visibility of indicators must still be verified in the UI layer even when metadata readback is correct.
- Some older program indicators do not carry `code`, even though live readback is otherwise usable.
