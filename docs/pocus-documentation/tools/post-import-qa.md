# `pocus_post_import_qa.py`

## Purpose

Runs API-only post-import QA across POCUS metadata without mutating the live instance.

## What It Checks

The script audits a broad set of metadata domains, including:

- programs
- program stages
- forms
- data elements
- tracked entity attributes
- datasets
- option sets
- naming and prefix consistency

## Outputs

The script writes:

- summary JSON
- detailed JSON
- detailed CSV

These are used as broad evidence, not as the only source of truth for UI behavior.

## When To Use

Use this script:

- immediately after imports
- before live mutation to establish current state
- after live mutation to spot broad regressions

## Limitations

- does not confirm Capture rendering
- may report noisy naming issues if naming conventions intentionally differ from script assumptions
- should be followed by targeted readback for high-risk repairs

## Recommended Command Pattern

- `python3 pocus_post_import_qa.py --config config.json`
