# POCUS Ultrasound Tracker Transition Spec

Date: April 8, 2026
Workspace: `/Users/sean/Documents/GitHub/dhis2Sync`
Instance assessed: `https://dev-dhis2.seedglobalhealth.org`

## Purpose

Define the new ultrasound tracker model that will exist alongside the current ultrasound event program.

Status update:

- tracker program created on QA: `lJj7Mehwwdg`
- tracked entity type created on QA: `ixhzvloogMw`
- repeatable stage created on QA: `dx45RwFv7CA`
- stage section grouping aligned on QA to match the live event-stage structure, excluding `Patient Demographics`

This specification reflects the confirmed stakeholder direction:

- the current ultrasound event program must remain untouched for now
- a new ultrasound tracker program should be created as a separate program
- the new tracker should support repeated scans for the same patient at the same facility
- patient matching/search should be based on:
  - name
  - gravida
  - parity
  - address
- later, existing event-program data can be ported into the new tracker

## Current Live State

### Current Ultrasound Tool

- Program: `Ks8KD6s1E2M`
- Name: `POC- UltraSound logbook`
- Type: `WITHOUT_REGISTRATION`
- Stage: `VnJpYVszysY`
- Stage count: `1`
- Live event count: `19`
- Org units attached: `1`
  - `Bo Government Hospital`

### Current Ultrasound Stage Structure

The live stage already captures patient-level fields, but only inside standalone events:

- `ehiaUX7CdEW` `POC - US - Name of patient`
- `U7az32tvPfm` `POC - US Gravida`
- `C4uSCKQOcR4` `POC - US Parity`
- `hdngAAEJnHS` `POC - US - Address`
- `ivDd2DvdAOL` `POC - US - Age`
- plus scanner, pregnancy, findings, management, and comment fields

### Current Limitation

Because the live program is `WITHOUT_REGISTRATION`, the same patient cannot accumulate multiple scan records as one tracked entity. Repeated visits are only separate events with repeated identity text.

## Target State

Create a new tracker program for longitudinal ultrasound follow-up.

### Core Outcome

- one tracked entity represents one patient within the ultrasound workflow
- one patient can have multiple repeatable scan events over time
- staff can search for a patient by:
  - name
  - gravida
  - parity
  - address

### Explicit Non-Goal For This Phase

- do not modify or delete the current event program `Ks8KD6s1E2M`
- do not port historical data yet during initial tracker creation

## Recommended Tracker Model

### Program

- New program type: `WITH_REGISTRATION`
- Suggested name: `POC - Ultrasound Patient Tracker`
- Suggested purpose: longitudinal patient scan tracking at facility level

### Tracked Entity Type

- Suggested TET name: `POC - Ultrasound Patient`

### Enrollment Model

- One enrollment per patient per facility
- `onlyEnrollOnce = false` at global metadata level is acceptable if the same patient may exist in multiple facilities
- operational rule:
  - do not create a second enrollment for the same patient at the same facility if an active enrollment already exists

This matches the stated goal of observing patients who receive multiple scans from the same facility.

## Proposed TEAs

These TEAs should be attached to the new tracker program and stored at registration level.

### Searchable TEAs

- `Patient name`
  - valueType: `TEXT`
  - searchable: `true`
  - displayInList: `true`
- `Gravida`
  - valueType: `INTEGER_ZERO_OR_POSITIVE`
  - searchable: `true`
  - displayInList: `true`
- `Parity`
  - valueType: `INTEGER_ZERO_OR_POSITIVE`
  - searchable: `true`
  - displayInList: `true`
- `Address`
  - valueType: `TEXT`
  - searchable: `true`
  - displayInList: `true`

### Non-Searchable But Useful Registration TEAs

- `Age`
  - valueType: `INTEGER_ZERO_OR_POSITIVE`
  - searchable: `false`
- `Patient composite key`
  - valueType: `TEXT`
  - searchable: `true`
  - unique: `false` unless stakeholder later insists on strict uniqueness

## Identity Strategy

The confirmed matching basis is:

- `name + gravida + parity + address`

Recommended implementation:

1. keep those four TEAs as separate searchable attributes
2. add one derived helper TEA called `Patient composite key`
3. populate that helper TEA using a normalized concatenation pattern such as:
   `lower(trim(name)) + "|" + gravida + "|" + parity + "|" + lower(trim(address))`

Reason:

- separate searchable TEAs preserve flexible search behavior
- the composite field gives a stable migration and deduplication handle
- this avoids forcing a fragile single-field identity model in the UI

Important:

- this composite key should initially be treated as a matching aid, not a hard guaranteed unique identifier
- strict uniqueness should only be enforced after reviewing real-world duplicate patterns and spelling variation

## Proposed Stage Model

### Stage 1: Scan Visit

- repeatable: `true`
- recommended stage name: `Ultrasound Scan Visit`

This stage should carry the event-specific scan content.

### Stage 1 Field Mapping From Current Event Program

Keep the following as scan-event DEs in the new tracker:

- `Name of Scanner`
- `Designation`
- `Location scan performed`
- `Reason scan performed`
- `First scan in pregnancy`
- `Gestational age`
- `New Finding`
- `All ultrasound findings NORMAL`
- findings checkboxes:
  - abnormal fetal heart rate
  - discrepancy between LMP and ultrasound dating
  - fetal malpresentation
  - low-lying placenta
  - multiple gestation
  - placenta previa
  - abnormal amniotic fluid volume
- management checkboxes:
  - emergent cesarean
  - planned cesarean
  - referral for additional imaging
  - referral to specialist at clinic
  - referral to hospital
- comments

### Stage 1 Section Layout

Use the live event-stage grouping as the guide for the tracker stage, with one intentional adjustment: omit `Patient Demographics` because those fields move to TEAs.

Tracker stage sections should therefore be:

- `Scanner Details`
  - `Name of Scanner`
  - `Designation`
- `Pregnancy details`
  - `Gestational age`
- `Scan Details`
  - `Location scan performed`
  - `Reason scan performed`
  - `All ultrasound findings NORMAL`
- `Complications Found on Ultrasound`
  - all complication finding DEs
  - `New Finding?`
- `Management of complications identified`
  - all management DEs
- `Other information`
  - `First scan in pregnancy`
- `Comments`
  - `Comments`

### Registration Versus Stage Split

Move these current event DEs into TEAs on the new tracker:

- `Name of patient`
- `Gravida`
- `Parity`
- `Address`
- `Age`

Keep the rest in the repeatable scan stage.

## Migration Mapping

When historical migration is approved, use this mapping:

### Event Program To TEAs

- `ehiaUX7CdEW` `Name of patient` -> `Patient name` TEA
- `U7az32tvPfm` `Gravida` -> `Gravida` TEA
- `C4uSCKQOcR4` `Parity` -> `Parity` TEA
- `hdngAAEJnHS` `Address` -> `Address` TEA
- `ivDd2DvdAOL` `Age` -> `Age` TEA

### Event Program To Repeatable Scan Stage

All remaining ultrasound event DEs should map into the new repeatable scan stage as the first migrated scan event for each matched patient.

### Matching Rule For Migration

For the first migration pass, match or create patients by normalized:

- name
- gravida
- parity
- address
- facility org unit

Recommended migration behavior:

1. build normalized composite key per event
2. group events by composite key plus org unit
3. create one TEI/enrollment per grouped patient
4. create one repeatable scan event per original ultrasound event
5. preserve original event date where available

## Live Comparison: What Exists Versus What Must Change

### Already Present In Live Ultrasound Event Program

- patient name field
- gravida field
- parity field
- address field
- age field
- scan findings and management fields
- section-based stage layout
- real live data

### Missing For The Target Tracker Model

- tracked entity type
- TEAs for patient identity
- searchable registration attributes
- repeatable scan stage on a `WITH_REGISTRATION` program
- longitudinal patient record across multiple scans
- migration logic from event data into tracker records

## Recommended Build Sequence

1. create new TET for ultrasound patients
2. create new TEAs
3. create new tracker program
4. attach program TEAs with searchable/display settings
5. create repeatable scan stage
6. attach migrated scan DEs to the new stage
7. align tracker stage sections to the live event-stage grouping, excluding patient demographics

## Implementation Notes From QA

- Existing TEAs were reused to avoid duplication:
  - `POCUS - Name`
  - `POCUS - Age`
- The instance did not behave safely for `ProgramStageSection` dry-run.
- A section payload sent with `dryRun=true` persisted test section objects during diagnosis.
- For future section work on this instance:
  - capture a backup first
  - avoid dry-run for `ProgramStageSection`
  - verify via direct readback from both the stage resource and `programStageSections` collection
7. validate registration and repeatable-event behavior on QA
8. only after acceptance, build a separate historical port script from `Ks8KD6s1E2M`

## Acceptance Criteria

The new tracker is ready for QA review when:

- a user can register a patient with:
  - name
  - gravida
  - parity
  - address
- those four fields are searchable in tracker entry
- the same patient can receive multiple scan events in one enrollment
- scan-level fields remain available per visit
- the old event program remains unchanged and still usable

## Risks And Notes

- Name and address spelling variation may create duplicate patients if uniqueness is enforced too early.
- Gravida and parity can change over time, so they are good search filters but imperfect lifelong identifiers.
- Facility must be part of the operational matching logic, because the stated goal is repeated scans from the same facility.
- Historical migration should be done only after the tracker structure is accepted and backed up.

## Immediate Next Implementation Task

Create a dry-run metadata design for:

- new ultrasound patient TET
- TEAs for name, gravida, parity, address, age, and composite key
- new tracker program
- repeatable `Ultrasound Scan Visit` stage
- field mapping artifact from live event DEs into TEAs and scan-stage DEs
