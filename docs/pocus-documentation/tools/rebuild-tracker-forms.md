# `rebuild_tracker_forms.py`

## Purpose

Rebuilds the tracker custom forms for the merged test stage and OSCE stage, then writes the updated HTML back to the linked `dataEntryForms` in DHIS2.

## When To Use

Use this script when:

- the tracker test form layout needs regeneration
- the OSCE form layout needs regeneration
- stale or broken tracker custom-form HTML must be re-applied from generator logic

Do not use it for minor metadata inspection. This is a live-mutation tool.

## Objects Affected

- program stage `PKSwRZ8G4B6`
- program stage `ZqHWdbIE9f5`
- test form `FzoZ9yWlDNk`
- OSCE form `yQkP5ABjk4U`

## Inputs

- DHIS2 credentials from `config.json` or QA environment variables
- local generator logic embedded in the script
- current live form linkage already present in DHIS2

## Outputs

Typical outputs include:

- fresh backups of the existing tracker form payloads
- rebuild result artifacts under `docs/seed-extracted/POCUS workbook_xlsx_xml/`
- updated `htmlCode` on the live form objects

## Mutation Scope

This script changes protected presentation surfaces.

It can affect:

- question order
- section layout
- visible labels
- comment placement
- rendered widgets

## Required Preconditions

Before running:

- confirm the defect is actually in form HTML and not browser cache
- capture fresh backups of both form objects
- confirm the current stage-to-form links are correct
- get explicit approval for form-presentation changes

## Verification After Run

Verify all of the following:

- live readback of `dataEntryForms/FzoZ9yWlDNk`
- live readback of `dataEntryForms/yQkP5ABjk4U`
- no unintended `<img>` tags or stale labels in the test form
- OSCE comments are present in HTML where expected
- Capture renders the form correctly after hard refresh

## Known Risks

- browser cache may make a successful update look broken
- generator changes can unintentionally alter visible order or labels
- reapplying HTML without checking linkage can hide the real root cause when the stage link is broken

## Recommended Command Pattern

- `python3 rebuild_tracker_forms.py`

Run read-only QA before and direct API readback after.
