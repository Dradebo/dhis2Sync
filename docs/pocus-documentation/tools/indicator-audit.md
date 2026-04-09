# `poc_indicator_audit.py`

## Purpose

Audits both classic indicators and program indicators across POCUS metadata and produces a consolidated analytic picture of the live indicator layer.

## What It Pulls

The script fetches:

- programs and staged data elements
- datasets and linked data elements
- classic indicators
- program indicators
- option sets

## When To Use

Use this script when:

- validating indicator coverage
- tracing data-element sources for indicators
- checking whether an indicator problem is structural or naming-related

## Limitation

This script is strong for inventory and structure, but targeted readback is still required before repairing sensitive program indicators.
