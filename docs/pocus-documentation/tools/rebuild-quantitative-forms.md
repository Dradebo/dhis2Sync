# `rebuild_quantitative_forms.py`

## Purpose

Rebuilds the custom forms for the quantitative patient survey and quantitative midwife survey programs.

## When To Use

Use this script when:

- quantitative survey layout must be regenerated
- visible fields or labels are out of order
- option layout or placeholders need to be re-applied from the maintained generator logic

## Objects Affected

- quantitative patient survey form
- quantitative midwife survey form
- their linked event-program stages and form payloads

## Inputs

- DHIS2 credentials from `config.json` or QA environment variables
- local form-generation logic in the script

## Outputs

- backups of current quantitative form payloads
- rebuild artifacts under `docs/seed-extracted/POCUS workbook_xlsx_xml/`
- updated live `dataEntryForms`

## Mutation Scope

High-risk presentation update.

This script can change:

- labels
- ordering
- widget arrangement
- placeholders
- visible spacing and grouping

## Required Preconditions

- verify that the issue is not a stale browser render
- capture fresh backups for the affected form objects
- get explicit approval before changing the visible form structure

## Verification After Run

- confirm stage-to-form links still point to the intended form ids
- review live HTML readback
- confirm browser rendering after hard refresh
- verify the expected visible fields are present and no duplicates were introduced

## Recommended Command Pattern

- `python3 rebuild_quantitative_forms.py`
