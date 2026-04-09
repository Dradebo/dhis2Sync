# POCUS Pre/Post Comparison Design Note

## Purpose

This note separates two different dashboard goals that are easy to confuse:

- side-by-side visualization of pre-test and post-test performance
- a true trainee-level improvement indicator

## What Can Be Visualized Now

The current tracker indicator layer already supports side-by-side dashboard visualization for:

- pre-test submissions
- pre-test mean score
- pre-test score percentage
- post-test submissions
- post-test mean score
- post-test score percentage

These are already included in:

- `docs/pocus-dashboard-spec.md:93`

This gives a valid dashboard comparison at the aggregate level.

## What Is Not Yet Modeled Cleanly

A true improvement indicator would answer a question like:

- how much did a trainee improve from pre-test to post-test?

That requires linking two separate events for the same trainee and comparing their scores directly.

The current tracker model does not expose that cleanly enough for a robust indicator because:

- pre-test and post-test are separate events
- the score is not modeled as an explicit stored summary value designed for cross-event comparison
- current dashboard-friendly indicators are event-level, not trainee-pair comparison metrics

## Recommended Interpretation

Use the current dashboard to show:

- pre-test performance
- post-test performance
- visible difference at the cohort or site level

Do not describe this as a trainee-level improvement indicator.

## Recommended Enhancement Path

If true improvement should be added, the cleaner path is:

1. add a stored pre-test total score data element
2. add a stored post-test total score data element
3. define how the comparison should be anchored at the trainee or enrollment level
4. create a derived improvement metric only after those fields exist and validate cleanly

## Dashboard Impact

### Current Dashboard

The existing `POC - Training Outcomes` dashboard should continue to show pre-test and post-test results side by side.

### Future Dashboard Enhancement

If the model is extended, add a second-phase tile such as:

- `Mean score improvement`
- `Share of trainees with score improvement`

Those tiles should remain deferred until the data model supports them directly.

## Recommendation

Proceed with:

- current side-by-side dashboard visualization now

Defer:

- true pre/post improvement indicator design until the scoring model is enhanced
