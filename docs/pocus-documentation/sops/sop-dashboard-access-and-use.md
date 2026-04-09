# SOP: Dashboard Access and Use

## Purpose

Standard operating procedure for accessing, interpreting, and using POC dashboards.

## Scope

This SOP defines how POCUS dashboards should be accessed, interpreted, and used on the live instance.

Current status:

- `4` live POCUS dashboards exist on the QA instance
- the current dashboard layer is private to the implementation user
- broader sharing remains an outstanding controlled change

## Responsible Roles

### Program / M&E Leads

- review dashboard outputs for decision-making
- confirm reporting-period context before interpretation
- escalate metric or visualization concerns

### Supervisors

- use dashboards for routine monitoring
- compare dashboard outputs against expected field reality
- flag discrepancies to the reporting or metadata owner

### Metadata / System Maintainers

- publish and maintain dashboard configuration
- preserve sharing and access settings
- validate that dashboard items align with live indicator logic

## Access Prerequisites

Before a dashboard is used operationally:

1. the dashboard must exist on the instance
2. the user must have the required sharing and read access
3. the underlying indicators and visualizations must be validated
4. the reporting period and filter assumptions must be understood by the user

## Dashboard Navigation

When dashboards are available:

1. open the correct dashboard by name
2. confirm the dashboard is the current approved version
3. confirm the active period, org unit, and filter context
4. review each tile in relation to its source program or dataset

Navigation rules:

- do not compare tiles across different reporting contexts without checking filters
- do not assume a dashboard tile is self-explanatory without the indicator reference

## Interpretation Guidance

Dashboard users should interpret dashboard content according to the indicator class:

### Tracker Indicators

- treat pre-test, post-test, and OSCE metrics as separate event-type measures
- use the explicit improvement tiles where available rather than inferring improvement from separate pre-test and post-test tiles

### IPDCF Indicators

- interpret as reviewed-record metrics, not population rates

### Quantitative Survey Indicators

- interpret as coded response counts or shares, not full sentiment distributions unless explicitly shown

### Aggregate Indicators

- interpret cautiously when denominator quality is still evolving

Users should cross-reference:

- `docs/pocus-documentation/indicator-reference.md`

## Sharing And Presentation Guidance

- Dashboards must be shared intentionally with the correct users and groups.
- A dashboard update that wipes sharing is a failed update.
- Before publishing a dashboard for use:
  - verify sharing
  - verify visible titles
  - verify item arrangement
  - verify the dashboard still points to the intended live analytics objects

## Issue Handling

When a dashboard looks wrong:

1. determine whether the issue is:
   - access-related
   - filter-related
   - indicator-related
   - visualization-related
   - stale metadata or sharing-related
2. confirm whether the dashboard object is current and shared correctly
3. confirm whether the underlying indicator or visualization is valid
4. pause use of the affected tile or dashboard if reliability is uncertain

Examples:

- if a tile is blank, check access and filters first
- if a metric conflicts with expected counts, check the underlying indicator definition
- if a dashboard disappears for some users, check sharing before assuming deletion

## Escalation Path

Escalate to the metadata or system owner when:

- the dashboard is missing
- the dashboard is visible only to some expected users
- the wrong filters or visualizations appear
- the dashboard shows metrics that do not align with validated indicator logic

Escalation action:

1. record the dashboard name
2. record the affected user or group
3. record the tile or metric in question
4. attach screenshots where possible

## Operating Boundary

- Do not use a dashboard for formal reporting until:
  - it exists live
  - its sharing is confirmed
  - its underlying indicators are validated
  - its filters and reporting-period assumptions are documented
- Do not treat private implementation dashboards as general-access operational dashboards until sharing is explicitly expanded and verified.
