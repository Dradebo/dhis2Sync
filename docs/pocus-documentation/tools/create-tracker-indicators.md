# `poc_create_tracker_indicators.py`

## Purpose

Creates the additional tracker program indicators required for the trainee progress tracker.

## When To Use

Use this script when:

- tracker indicators are missing entirely
- a clean create is safer than patching existing broken indicators
- a new environment needs the expected tracker indicator set

## Objects Affected

- tracker program indicators under program `l2ID8Y8XC3M`

## Inputs

- DHIS2 credentials from local config or QA environment variables
- hard-coded indicator definitions inside the script

## Outputs

- pre-create indicator backup artifacts
- create-response artifacts in `docs/seed-extracted/POCUS workbook_xlsx_xml/`

## Required Preconditions

- audit existing program indicators first to avoid duplicates
- capture fresh backups including sharing and all functional fields
- confirm whether a restore or patch is safer than create

## Verification After Run

- expected indicator count exists
- each indicator reads back with intact `expression`, `filter`, `aggregationType`, and `analyticsType`
- names, short names, and codes are correct
- indicators appear in the intended program and stage contexts

## Recommended Command Pattern

- `python3 poc_create_tracker_indicators.py`
