# POCUS Dashboard Specification

## Purpose

This document defines the initial dashboard package for the POCUS DHIS2 implementation. It is the design baseline to use before creating any live dashboard, visualization, event chart, or event report metadata.

This is a specification document, not evidence that dashboards already exist live.

## Current State

- there are currently `0` live POCUS dashboards
- there are currently `0` live POCUS visualizations, event charts, and event reports in the QA instance
- dashboard work is therefore net-new metadata implementation work

Reference:

- `docs/seed-extracted/POCUS workbook_xlsx_xml/live_instance_source_of_truth_2026-03-11.md`
- `docs/pocus-documentation/indicator-reference.md`

## Design Principles

- start with a small dashboard set that can be validated end to end
- prefer indicators that already exist and are stable in live metadata
- avoid dashboard tiles that imply unsupported analytics
- keep audience, filter context, and interpretation scope explicit
- preserve sharing settings before and after any live dashboard update

## Audience Model

### Dashboard 1: Training Outcomes

Primary users:

- program leads
- trainers
- supervisors
- M&E staff

Primary use:

- review trainee assessment volume and performance outcomes

### Dashboard 2: Clinical Record Review

Primary users:

- program leads
- supervisors
- clinical quality reviewers
- M&E staff

Primary use:

- review IPDCF abstraction volume and key clinical/utilization patterns

### Dashboard 3: Survey Findings

Primary users:

- program leads
- supervisors
- M&E staff

Primary use:

- review patient and midwife survey response patterns

### Dashboard 4: Facility Logbook Review

Primary users:

- program leads
- facility supervisors
- M&E staff

Primary use:

- review service-level aggregate activity and referral or outcome patterns from the logbook datasets

## Global Dashboard Rules

Every dashboard should:

- have a clear title beginning with `POCUS -`
- use only validated indicators and analytics objects
- expose period and org unit context clearly
- avoid mixing incompatible reporting scopes in one tile
- avoid presenting pre-test and post-test improvement as a direct longitudinal measure unless that metric is explicitly modeled later
- be shared intentionally with the correct users and groups

## Dashboard Package

## 1. `POC - Training Outcomes`

### Objective

Provide a compact view of trainee assessment activity and results across the tracker workflow.

### Tile Set

1. **Pre-test submissions**
   - source: `RylWgYo6hMd`
   - type: single-value visualization
   - period: event date / selected period
   - org unit: training site or selected org unit

2. **Pre-test mean score**
   - source: `XsoTnbV7ZkL`
   - type: single-value visualization
   - period: event date / selected period

3. **Pre-test score percentage**
   - source: `EzVaz4JrMTd`
   - type: single-value visualization
   - period: event date / selected period

4. **Post-test submissions**
   - source: `eFaQSjgPAqG`
   - type: single-value visualization
   - period: event date / selected period

5. **Post-test mean score**
   - source: `w7E0US5SSBM`
   - type: single-value visualization
   - period: event date / selected period

6. **Post-test score percentage**
   - source: `Faepk24k5oz`
   - type: single-value visualization
   - period: event date / selected period

7. **OSCE evaluation count**
   - source: `MvqD37wwf64`
   - type: single-value visualization
   - period: event date / selected period

8. **OSCE mean score**
   - source: `hzjIJjzih0w`
   - type: single-value visualization
   - period: event date / selected period

9. **OSCE score percentage**
   - source: `vMPEk6zlD1Z`
   - type: single-value visualization
   - period: event date / selected period

10. **OSCE pass rate**
    - source: `qxinQdimDYM`
    - type: single-value visualization
    - period: event date / selected period

### Optional Second-Phase Tiles

- line chart for pre-test submissions by month
- line chart for post-test submissions by month
- line chart for OSCE pass rate by month

These should be phase two because they depend on clean period behavior and stronger visualization QA.

### Explicit Exclusions

- no direct pre/post improvement tile yet
- no inferred trainee-level longitudinal gain metric

## 2. `POC - Clinical Record Review`

### Objective

Provide a view of IPDCF event volume, ultrasound use, pregnancy history patterns, and delivery-related flags.

### Tile Set

1. **Reviewed records**
   - source: `wjdV3oZS5Nn`
   - type: single-value visualization

2. **Records with ultrasound use**
   - source: `v40WzxId3Qy`
   - type: single-value visualization

3. **Mean scans per reviewed record**
   - source: `e0O2uoNxSUt`
   - type: single-value visualization

4. **Mean prenatal visits**
   - source: `ZmW3f6SGCHD`
   - type: single-value visualization

5. **Mean previous pregnancies**
   - source: `Ru3K1c0pj8J`
   - type: single-value visualization

6. **Mean previous cesareans**
   - source: `qcdwtUfzDDW`
   - type: single-value visualization

7. **Records with pregnancy-related ultrasound received**
   - source: `EpTfHeelQ29`
   - type: single-value visualization

8. **Gestational diabetes in most recent pregnancy**
   - source: `onYCCUJGqZk`
   - type: single-value visualization

9. **Placenta previa in most recent pregnancy**
   - source: `RZUNH5eoh5J`
   - type: single-value visualization

10. **Planned cesarean deliveries**
    - source: `AoWAitAsA2F`
    - type: single-value visualization

11. **Emergent cesarean deliveries**
    - source: `ZLtQr6b4anV`
    - type: single-value visualization

### Optional Second-Phase Tiles

- monthly trend chart for reviewed records
- bar chart comparing planned versus emergent cesarean counts

### Interpretation Notes

- these are reviewed-record analytics, not population rates
- no dashboard language should imply population-level prevalence

## 3. `POC - Survey Findings`

### Objective

Provide a view of respondent volume and key positive-response metrics across the quantitative patient and midwife surveys.

### Tile Set

#### Quantitative Patient Survey

1. **Patient response volume**
   - source: `L1xpAEZOQx5`
   - type: single-value visualization

2. **Procedure explained before scan**
   - source: `Mwk6i2crYuG`
   - type: single-value visualization

3. **Very satisfied with ultrasound today**
   - source: `ZT9jFYvpPJR`
   - type: single-value visualization

4. **Very satisfied with care today**
   - source: `BA88rU1NTKb`
   - type: single-value visualization

5. **Would return for future ultrasound**
   - source: `GldLJ1mrzHg`
   - type: single-value visualization

6. **Recommend ultrasound likely**
   - source: `I9RPKiZhBoC`
   - type: single-value visualization

#### Quantitative Midwife Survey

7. **Midwife response volume**
   - source: `a8MC3iX2bH6`
   - type: single-value visualization

8. **Current use never**
   - source: `LrQPtY0B1Kj`
   - type: single-value visualization

9. **Overall opinion positive**
   - source: `wwngnDidNU1`
   - type: single-value visualization

10. **Recommend POC very likely**
    - source: `vgEm9JDy1P5`
    - type: single-value visualization

### Optional Second-Phase Tiles

- bar chart separating patient and midwife response volumes by period
- chart of top positive-response measures over time

### Interpretation Notes

- current indicators emphasize positive-category or response-volume outputs
- they do not represent full sentiment distributions

## 4. `POC - Facility Logbook Review`

### Objective

Provide a focused view of the currently available classic aggregate indicators from the maternity ward and ultrasound logbook datasets.

### Aggregate Indicator Scope

The current classic indicator layer in scope is centered on:

- `POCUS - Ultrasound Logbook`
- `POCUS - Maternity Ward Logbook`

The current live audit baseline referenced `15` classic indicators in scope, but only a narrower validated subset is appropriate for the first dashboard release.

### First-Phase Tile Set

#### Ultrasound Logbook

1. **Referral rate**
   - source: `jO1WvmlJxxB`
   - type: single-value visualization
   - interpretation: share of scans resulting in referral

2. **Hospital referral share**
   - source: `UuYbbtdv5ps`
   - type: single-value visualization
   - interpretation: share of referrals going to hospital

3. **Specialist referral share**
   - source: `KaXk9DPApZK`
   - type: single-value visualization
   - interpretation: share of referrals sent to a specialist physician

4. **Additional imaging referral share**
   - source: `fH9w1bBIHNI`
   - type: single-value visualization
   - interpretation: share of referrals sent for additional imaging

5. **Planned cesarean rate per scan**
   - source: `YtVcK2k2q7L`
   - type: single-value visualization

6. **Emergent cesarean rate per scan**
   - source: `DcO3RLKsqqd`
   - type: single-value visualization

7. **Fetal distress share among emergent cesareans**
   - source: `BmrkgIDBId2`
   - type: single-value visualization

#### Maternity Ward Logbook

8. **Preterm vaginal share**
   - source: `qKNCDBCXvzy`
   - type: single-value visualization

### Second-Phase Aggregate Tiles

The following classic indicators exist or are implied by earlier audit material, but should be phase two pending naming, validation, and interpretation confirmation:

- detected complications leading to planned cesarean rate
- detected complications leading to emergent cesarean rate
- detected complications requiring additional imaging rate
- detected complications requiring hospital referral rate
- detected complications requiring specialist referral rate
- detected complications other rate
- bedside ultrasound coverage indicator `spXdNlPsgyY`

### Aggregate Interpretation Notes

- aggregate indicators are logbook-based service metrics, not person-level outcomes
- denominator quality matters more here than in several of the event-program indicators
- any tile with unstable denominator assumptions should stay out of the first dashboard release
- the aggregate dashboard should remain narrower than the program-indicator dashboards until denominator and data-quality behavior are confirmed

## Filter And Scope Assumptions

The initial dashboard package should use:

- org unit filters appropriate to implementation sites
- standard period filters supported by the current event/program data
- titles that make scope explicit

Before publication, confirm:

- whether monthly period is the correct default for dashboard use
- whether users need a site-level org unit default
- whether the same org unit hierarchy applies cleanly across tracker, IPDCF, and survey workflows
- whether aggregate datasets should use the same default period and org unit scope as the event-program dashboards

## Visualization Standards

Initial phase should prefer:

- single-value tiles for validated indicators
- simple line charts only where period behavior is already trusted
- minimal styling complexity

Avoid in phase one:

- dense multi-series charts
- mixed-scope composite tiles
- maps
- event reports unless there is a clear review use case
- aggregate tiles with unresolved denominator logic

## Sharing Model

Before a dashboard is considered complete:

- sharing must be explicitly set for the intended users and groups
- dashboard items must remain visible after save
- sharing must be verified again after any update

Any dashboard update that wipes or weakens sharing should be treated as a failed update.

## Build Sequence

Recommended implementation order:

1. create dashboard item specifications
2. create the underlying visualizations
3. verify each visualization against live indicator logic
4. create dashboards and place the validated items
5. apply intentional sharing
6. verify dashboard rendering and access in the UI
7. record accountability artifacts and update repo docs

## Acceptance Criteria

The first dashboard package is accepted only when:

- all specified dashboard objects exist live
- every live tile points to the intended indicator or visualization
- titles and arrangement are clear
- sharing is correct and preserved
- period and org unit assumptions are documented
- UI review confirms the dashboards render correctly for intended users

## Open Decisions

The following should be confirmed before live build:

- exact dashboard names if Seed prefers a different naming pattern
- default period for dashboard views
- default org unit scope
- whether any second-phase charts should be promoted into the first release
- whether classic aggregate indicators should be included now or deferred
