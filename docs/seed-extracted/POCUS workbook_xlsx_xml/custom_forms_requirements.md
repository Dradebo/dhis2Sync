# POCUS Custom Forms Requirements (Programs + DataSets)

Date: 2026-03-05
Instance: `https://dev-dhis2.seedglobalhealth.org`
Scope: POCUS programs and POCUS aggregate data sets used by the data collection tools.

## 1) Current Metadata Snapshot

### Programs (live)
- Total POCUS programs: `7`
- Event programs (`WITHOUT_REGISTRATION`): `6`
- Tracker programs (`WITH_REGISTRATION`): `1` (`l2ID8Y8XC3M`)
- All program stages have `programStageSections = 0`
- All program stages have `dataEntryForm = null`
- All programs have `programRules = 0`

Program-level observations:
- `qd0vN0vV8G1` (POCUS - Quantitative Midwife Survey) has `0` assigned org units
- `fkKwvjpL9lL` (POCUS - Quantitative Patient Survey) has `0` assigned org units
- Other POCUS programs generally have `46` assigned org units

### DataSets (live)
- Total POCUS data sets: `2`
- `cvbuXhPaoXv` POCUS - Maternity Ward Logbook: `6` data elements, `0` sections, `formType=DEFAULT`
- `kiRLtIkWxiT` POCUS - Ultrasound Logbook: `14` data elements, `0` sections, `formType=DEFAULT`
- Both data sets:
- `mobile=false`
- `renderAsTabs=false`
- `periodType=Monthly`
- `timelyDays=15`
- `compulsoryFieldsCompleteOnly=false`
- `validCompleteOnly=false`

## 2) Required for DataSets Custom Forms

### Core DHIS2 requirements
- Create `sections` for each data set and assign data elements in explicit order.
- Set required (`compulsory`) data set elements where operationally needed.
- Define how pre/post intervention is captured:
- Option A: separate data sets/forms for pre vs post.
- Option B: category disaggregation or explicit data element for intervention phase.
- Confirm if monthly period should remain, or if custom period windows are needed for chart abstraction rounds.

### Content coverage requirements from source tools
- `Maternity Ward Logbook` paper tool has substantially more detail than 6 live DEs.
- Required minimum expansion for full fidelity:
- Planned cesarean reasons (multiple lines) as count-capture fields.
- Emergent cesarean reasons (multiple lines) as count-capture fields.
- Maintain totals + reason-level counts with validation logic (totals vs sum of reasons).

- `Ultrasound Logbook` paper tool has large complication-by-location-by-management matrix.
- Required minimum expansion for full fidelity:
- Separate capture for ANC vs MW location counts.
- Complication type rows.
- Management action counts per location and complication.
- Validation logic for consistency between totals and component rows.

## 3) Required for Program Custom Forms

### Core DHIS2 requirements
- Add `programStageSections` for all event stages and tracker stages that need grouped UI.
- Enforce stage data element order per tool flow.
- Add program rules + rule variables for conditional display/requiredness.
- Define `compulsory` flags for critical fields (consent, key identifiers, mandatory clinical answers).
- Set clear `executionDateLabel` per event stage where blank.

### Program-specific requirements
- `sRT2req8SUi` Individual Patient Data Collection Form:
- Stage now has DE mappings, but still needs section structure + skip logic.
- Add conditional logic for branches like referral details, prior pregnancy history, and complication follow-up details.

- `qd0vN0vV8G1` Quantitative Midwife Survey:
- Assign org units before rollout (currently 0).
- Add sections to group barriers, confidence, findings, frequency, recommendation blocks.

- `fkKwvjpL9lL` Quantitative Patient Survey:
- Assign org units before rollout (currently 0).
- Add sections + skip logic around referral, previous pregnancies, prior scans, concern details.

- `ZAoGcrlSMJ8`, `UbTzr1GOEvp` Qualitative surveys:
- Add simple sectioning and requiredness for key narrative fields.

- `vIlDkm2XZ47` Course Assessment:
- Add section for question blocks and ensure question order is fixed.

- `l2ID8Y8XC3M` Tracker:
- Keep TEA structure, add stage sections for Pretest/Post-test/OSCE to improve data entry usability.

## 4) Gap Classification Before Custom Form Build

### Blockers
- Org unit assignment missing on two production event programs:
- `qd0vN0vV8G1`
- `fkKwvjpL9lL`

### High-priority gaps
- No section scaffolding (`sections` / `programStageSections`) across datasets/program stages.
- No program rule scaffolding for conditional form behavior.
- Logbook data sets likely under-modeled relative to paper tools (if full fidelity is required).

### Accepted/known (non-blocking)
- `dataElement code` can remain blank for current approach.

## 5) Build-Readiness Decisions Needed

Before implementing custom forms, lock these decisions:
- Fidelity mode for logbooks:
- `full-fidelity` (mirror paper form exactly)
- `lean-digital` (capture only agreed KPI subset)
- Pre/post intervention representation for maternity logbook.
- Validation strictness:
- soft warnings only
- hard required checks on totals/subtotals/critical fields

## 6) Recommended Next Implementation Sequence

1. Assign org units to `qd0vN0vV8G1` and `fkKwvjpL9lL`.
2. Define final section layouts for all 2 data sets and 9 program stages.
3. Implement program rules for skip logic on patient and midwife quantitative tools + individual patient form.
4. If full-fidelity logbooks are required, expand DE model first, then build dataset sections.
5. Final QA pass on section ordering, requiredness, and conditional behavior.
