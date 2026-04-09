# `poc_prefix_audit.py`

## Purpose

Audits naming consistency for key metadata fields such as `name`, `shortName`, and `formName`.

## When To Use

Use this script when:

- cleaning up naming consistency
- assessing workbook-to-live naming drift
- preparing for documentation or standardization work

## Caution

Naming audits can produce false urgency if the live environment intentionally mixes `POC` and `POCUS` conventions. Treat findings as review input, not automatic defects.
