# `pocus_form_alignment_matrix.py`

## Purpose

Builds an evidence matrix that compares expected form structure against live metadata links and rendered custom-form field order.

## What It Compares

For each targeted form, the script compares:

- expected data-element order from curated source layouts
- live stage or dataset linkage
- rendered form field order in live HTML

## Classification Output

Rows are classified into statuses such as:

- `aligned`
- `missing_de`
- `de_exists_not_linked`
- `linked_not_rendered`
- `rendering_order_issue`
- `linked_not_in_expected`
- `rendered_not_linked`

## When To Use

Use this script when:

- a form appears structurally wrong
- workbook-to-live alignment must be evidenced
- a rebuild candidate needs proof before mutation

## Dependencies

This script imports shared helpers from `pocus_repair_forms_and_ou.py`.
