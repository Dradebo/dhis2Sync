# `restore_prechange_form_html.py`

## Purpose

Restores a prior custom-form HTML payload from a saved backup artifact.

## When To Use

Use this script only when:

- you have confirmed the current form HTML is the cause of the regression
- you have a known-good backup payload
- rollback is safer than forward repair

## Caution

This is a rollback tool for protected presentation surfaces. Verify the target form id and backup source before use.
