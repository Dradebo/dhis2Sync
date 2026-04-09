# `pocus_sync_tracker_test_rules.py`

## Purpose

Synchronizes tracker test-stage hide-rule logic for the merged pre-test and post-test stage.

## What It Uses

The script is built around:

- tracker program `l2ID8Y8XC3M`
- test stage `PKSwRZ8G4B6`
- selector data element `EdIWABOG6de`
- option codes `Pre-test` and `Post test`

## When To Use

Use this script when:

- merged test-stage branching is broken
- pre-test and post-test visibility rules are out of sync
- a new environment needs the expected rule structure

## Caution

This script changes rules and rule variables. Treat it as live mutation even though it does not rewrite form HTML.
