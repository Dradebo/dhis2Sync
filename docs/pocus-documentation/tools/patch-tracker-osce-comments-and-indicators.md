# `patch_tracker_osce_comments_and_indicator_display.py`

## Purpose

Maintains the tracker OSCE stage by repairing comment field support, preserving stage ordering, regenerating the OSCE form, and maintaining tracker indicator display behavior.

## Why This Tool Is Sensitive

This script touches multiple high-risk metadata types at once:

- `dataElements`
- `programStages`
- `dataEntryForms`
- `programIndicators`

It is the highest-risk tool in the current POCUS script set.

## When To Use

Use this script when:

- OSCE comment data elements must be created or restored
- OSCE comment fields are missing from the stage layout
- OSCE form HTML must be regenerated after comment changes
- tracker indicators should display in form and need metadata maintenance

## Important Repair History

On March 13, 2026, this script was identified as having an unsafe partial-update path for program indicators. That behavior risked wiping:

- `expression`
- `filter`
- `aggregationType`
- `analyticsType`
- `code`
- sharing and other functional fields

The local script was patched to preserve full indicator bodies and not drop the program stage `dataEntryForm` link when updating the OSCE stage.

## Objects Affected

Primary scope:

- OSCE stage `ZqHWdbIE9f5`
- OSCE form `yQkP5ABjk4U`
- tracker program indicators under program `l2ID8Y8XC3M`
- OSCE comment data elements

## Required Preconditions

Before running:

- capture fresh backups of the stage, form, indicators, and any target comment data elements
- verify the current stage-to-form link by API readback
- verify whether the issue is metadata-side or browser-side
- confirm that sharing settings are preserved in backups
- get explicit approval for presentation changes

## Verification After Run

Minimum verification:

- OSCE stage reads back with `dataEntryForm.id = yQkP5ABjk4U`
- all expected OSCE comment DEs are linked to the stage
- live OSCE form HTML contains comment textareas
- tracker indicators still read back with `expression`, `filter`, `aggregationType`, `analyticsType`, and `code`
- `displayInForm = true` remains set where intended

## Known Failure Modes

- partial indicator updates can silently corrupt analytics objects
- stage rewrite can break the form link if not preserved explicitly
- HTML may be correct while Capture still shows stale content until hard refresh

## Recommended Command Pattern

- `python3 patch_tracker_osce_comments_and_indicator_display.py`

Use only with fresh backups and immediate readback verification.
