# POCUS Ultrasound Porting Assessment

Date: April 8, 2026
Workspace: `/Users/sean/Documents/GitHub/dhis2Sync`
Instance checked: `https://dev-dhis2.seedglobalhealth.org`

## Current Live Check

### Existing Event Program

- Program: `Ks8KD6s1E2M`
- Name: `POC- UltraSound logbook`
- Type: `WITHOUT_REGISTRATION`
- Org units attached: `1`
  - `GZhFMFsLCxH` `Bo Government Hospital`
- Stage: `VnJpYVszysY`
- Stage DE count: `26`
- Stage section count: `8`

### New Tracker Program

- Program: `lJj7Mehwwdg`
- Name: `POC - Ultrasound Patient Tracker`
- Type: `WITH_REGISTRATION`
- Tracked entity type: `ixhzvloogMw` `POC - Ultrasound Patient`
- Org units attached: `1`
  - `GZhFMFsLCxH` `Bo Government Hospital`
- Stage: `dx45RwFv7CA` `Ultrasound Scan Visit`
- Stage DE count: `21`
- Stage section count: `7`

### Tracker Registration Attributes

- `RfWNHJjZirX` `POCUS - Name`
- `yscVMd9U54I` `POC - US Patient - Gravida`
- `pn4yS4cYlmf` `POC - US Patient - Parity`
- `B3xiIToPsRD` `POC - US Patient - Address`
- `ulCIV0LTRgR` `POCUS - Age`
- `z4V6bt4pWwO` `POC - US Patient - Composite key`

### Tracker Stage Grouping

The tracker stage is aligned to the event-stage grouping, excluding patient demographics because those fields now live as TEAs:

- `Scanner Details`
- `Pregnancy details`
- `Scan Details`
- `Complications Found on Ultrasound`
- `Management of complications identified`
- `Other information`
- `Comments`

## Event Data Assessment

### Accessible Event Volume

- Live event rows read from `Ks8KD6s1E2M`: `19`

### Identity Completeness

Using the intended matching basis:

- `Name of patient`
- `Gravida`
- `Parity`
- `Address`

All `19` current event rows have all four identity fields populated.

### Distinct Patient Keys

Using normalized:

- `name`
- `gravida`
- `parity`
- `address`
- `orgUnit`

Current result:

- distinct patient keys: `19`
- repeated keys with multiple scans: `0`

This means the current QA event data does not yet contain any same-facility repeat-scan collisions under the chosen matching rule.

### Implication

For the current QA data, first-time migration is straightforward:

- `19` event rows would map to `19` tracked patients
- each patient would receive `1` enrollment
- each patient would receive `1` scan event

The longitudinal benefit of the tracker is still correct, but it will not be visibly demonstrated by the current dummy/live QA event sample because no duplicate patient keys exist yet.

## Porting Design

### Source To Target Mapping

Move these event DEs into TEAs:

- `ehiaUX7CdEW` `Name of patient` -> `RfWNHJjZirX` `POCUS - Name`
- `U7az32tvPfm` `Gravida` -> `yscVMd9U54I` `POC - US Patient - Gravida`
- `C4uSCKQOcR4` `Parity` -> `pn4yS4cYlmf` `POC - US Patient - Parity`
- `hdngAAEJnHS` `Address` -> `B3xiIToPsRD` `POC - US Patient - Address`
- `ivDd2DvdAOL` `Age` -> `ulCIV0LTRgR` `POCUS - Age`

Derived TEA:

- `z4V6bt4pWwO` `POC - US Patient - Composite key`
  - recommended value:
    - `lower(trim(name)) + "|" + gravida + "|" + parity + "|" + lower(trim(address))`

Move the remaining `21` event DEs into the repeatable tracker stage `dx45RwFv7CA`.

### Porting Algorithm

1. Read all source events from `Ks8KD6s1E2M`.
2. Extract identity fields and normalize:
   - lowercase
   - trim
   - collapse repeated spaces
3. Build patient key from:
   - normalized `name`
   - raw `gravida`
   - raw `parity`
   - normalized `address`
   - `orgUnit`
4. Group source events by that key.
5. For each group:
   - create or find one tracker TEI
   - populate TEAs
   - create one enrollment in `lJj7Mehwwdg`
6. For each source event in that group:
   - create one repeatable scan event in `dx45RwFv7CA`
   - preserve original event date
   - map all non-identity DE values into the scan event
7. Record source-to-target linkage locally for rollback and audit:
   - source event id
   - target tracked entity id
   - target enrollment id
   - target event id

## Recommended Import Behavior

### Initial Port

Because current QA data shows `19` distinct patient keys and no duplicates:

- this can be run as an initial create-only migration if the tracker is confirmed empty

### Safer Re-runnable Port

The better long-term design is idempotent upsert behavior:

1. look up existing tracker patient by composite key + org unit
2. if no patient exists:
   - create TEI + enrollment
3. if patient exists:
   - reuse that TEI/enrollment
4. before creating a scan event, check whether a migrated event with the same source event id has already been created
5. only create missing scan events

This avoids duplicate patients and duplicate scan events when the script is re-run.

## Current Blocker

I re-checked tracker access after the reported sharing update on April 8, 2026.

Observed result:

- program metadata is readable
- stage metadata is readable
- tracker data is still blocked

Observed API responses on April 8, 2026 after the sharing update:

- program `lJj7Mehwwdg` sharing: readable and now broadly writable at metadata level
- stage `dx45RwFv7CA` sharing: readable and publicly writable at metadata level
- tracker data read on `lJj7Mehwwdg`: still blocked with:
  - `Current user is not authorized to read data from selected program's tracked entity type: ixhzvloogMw`
- tracker stage event read on `dx45RwFv7CA`: still blocked with:
  - `User has no access to program stage: dx45RwFv7CA`

Practical effect:

- I still cannot confirm real tracker data contents using the current credentials
- the tracker may still be empty, but that is not yet verified by authorized tracker-data readback
- before actual porting, the migration script should either:
  - run under credentials with tracker data read/write access, or
  - sharing/data access must also be corrected on:
    - tracked entity type `ixhzvloogMw`
    - tracker program stage `dx45RwFv7CA` for data access, not just metadata visibility

## Operational Recommendation

Before porting:

1. verify tracker data access for the migration user on:
   - program `lJj7Mehwwdg`
   - tracked entity type `ixhzvloogMw`
   - stage `dx45RwFv7CA`
2. confirm whether tracker data is empty
3. capture a pre-port backup:
   - source event payloads
   - current tracker TEIs/enrollments/events
4. run the port as an idempotent migration, not a one-shot blind create
5. verify counts after import:
   - source events
   - created/reused patients
   - created scan events
   - duplicate-key collisions

## Bottom Line

As of April 8, 2026:

- the tracker metadata is structurally ready for porting
- the event data is clean enough to port
- the current QA source data would produce `19` patients and `19` scan events
- no multi-scan same-patient cases are present yet in the current event sample
- tracker data access was later corrected and the initial port was executed successfully

## Port Execution Result

Migration executed on April 8, 2026 using:

- `/Users/sean/Documents/GitHub/dhis2Sync/port_pocus_ultrasound_events_to_tracker.py`

Observed result after write + readback:

- source events: `19`
- created TEIs: `19`
- created enrollments: `19`
- created tracker scan events: `19`
- tracker readback after port:
  - `19` TEIs
  - `19` scan events

Artifacts:

- pre-port backup:
  - `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/ultrasound_tracker_port_backup_2026-04-08T11-03-57Z.json`
- apply accountability:
  - `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/ultrasound_tracker_port_apply_2026-04-08T11-03-57Z.json`
- post-port no-op rerun plan:
  - `/Users/sean/Documents/GitHub/dhis2Sync/docs/seed-extracted/POCUS workbook_xlsx_xml/ultrasound_tracker_port_plan_2026-04-08T11-06-36Z.json`

The hardened migration script now recognizes the migrated tracker state correctly and proposes:

- `0` additional TEIs
- `0` additional enrollments
- `0` additional scan events

on a repeat planning run against the same QA data.
