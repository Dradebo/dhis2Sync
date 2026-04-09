# `pocus_repair_forms_and_ou.py`

## Purpose

Provides broader repair and alignment support for POCUS custom forms and certain org-unit related metadata dependencies. It also exposes shared helpers consumed by other QA and alignment scripts.

## When To Use

Use this script when:

- a broader repair is needed beyond a single form update
- multiple scripts depend on its helper logic for normalized layout analysis
- org-unit aligned repair or deeper metadata synchronization is required

## Important Note

This script is both an executable tool and a dependency module for other scripts such as `pocus_form_alignment_matrix.py` and `pocus_implicit_grouping_report.py`.

Changes to this file can affect multiple downstream tools.

## Risk Level

Potentially very high if executed for live mutation; medium-to-high even when edited locally because shared helper behavior may change audit outputs.
