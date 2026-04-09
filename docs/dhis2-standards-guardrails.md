# DHIS2 Standards Guardrails (Research Baseline)

Date: February 27, 2026

## Authoritative Sources Used

1. DHIS2 integration overview (official developer docs):  
   https://developers.dhis2.org/docs/integration-overview
2. Live DHIS2 2.42 OpenAPI (official API contract):  
   https://play.im.dhis2.org/dev-2-42/api/openapi.json
3. Live DHIS2 2.42 schema registry (official object constraints):  
   https://play.im.dhis2.org/dev-2-42/api/schemas.json?paging=false
4. Program schema detail endpoint:  
   https://play.im.dhis2.org/dev-2-42/api/schemas/program
5. Program stage schema detail endpoint:  
   https://play.im.dhis2.org/dev-2-42/api/schemas/programStage
6. Data element schema detail endpoint:  
   https://play.im.dhis2.org/dev-2-42/api/schemas/dataElement
7. Data set schema detail endpoint:  
   https://play.im.dhis2.org/dev-2-42/api/schemas/dataSet
8. Metadata import endpoint:  
   https://play.im.dhis2.org/dev-2-42/api/metadata
9. Period types endpoint:  
   https://play.im.dhis2.org/dev-2-42/api/periodTypes

## Core Standards To Enforce In Workbooks

### 1) Program Modeling

- `program.programType` is required and valid values are:
  - `WITH_REGISTRATION` (tracker program with enrollment/TEI context)
  - `WITHOUT_REGISTRATION` (event program)
- Program required fields include:
  - `skipOffline`, `categoryCombo`, `name`, `shortName`, `programType`

### 2) Program Stage Modeling

- Program stage required fields include:
  - `name`, `minDaysFromStart`, `repeatable`, `referral`
- Program stage data element link object (`programStageDataElement`) required fields:
  - `skipAnalytics`, `dataElement`, `compulsory`

### 3) Data Element Modeling

- Data element required fields include:
  - `aggregationType`, `domainType`, `categoryCombo`, `valueType`, `zeroIsSignificant`, `name`, `shortName`
- `domainType` valid values:
  - `AGGREGATE`, `TRACKER`
- Field evidence from live 2.42 data:
  - Data sets in production use `AGGREGATE` domain type DEs.
  - Event/tracker program stages use `TRACKER` domain type DEs.

### 4) Data Set Modeling

- Data set required fields include:
  - `categoryCombo`, `name`, `shortName`, `mobile`, `periodType`
- Relevant optional fields for clean design:
  - `formType` (`DEFAULT`, `CUSTOM`, `SECTION`, `SECTION_MULTIORG`)
  - `timelyDays`, `openFuturePeriods`, `expiryDays`
  - `section` objects for grouping data elements

### 5) Option Set Modeling

- Option set required fields:
  - `name`, `valueType`
- Option required fields:
  - `code`, `name`
- `valueType` uses DHIS2 constants (e.g. `TEXT`, `BOOLEAN`, `DATE`, `NUMBER`, `INTEGER_*`, etc.).

### 6) Metadata Import Controls

- Metadata import endpoint supports key import params:
  - `importStrategy` default `CREATE_AND_UPDATE`
  - `importMode` default `COMMIT` (`VALIDATE` for dry-run)
  - `atomicMode` default `ALL`
  - `flushMode` default `AUTO`
  - `preheatMode` default `REFERENCE`
  - `skipSharing` default `false`
  - `skipValidation` default `false` (recommended to keep false)
- Enumerations (2.42 OpenAPI):
  - `ImportStrategy`: `CREATE`, `UPDATE`, `CREATE_AND_UPDATE`, `DELETE`, `SYNC`, `NEW_AND_UPDATES`, `NEW`, `UPDATES`, `DELETES`
  - `ObjectBundleMode`: `COMMIT`, `VALIDATE`
  - `AtomicMode`: `ALL`, `NONE`
  - `FlushMode`: `OBJECT`, `AUTO`
  - `PreheatMode`: `REFERENCE`, `ALL`, `NONE`

## Practical Guardrails For Seed Workbooks

1. Event program workbook DEs must be `domainType=TRACKER`.
2. Aggregate data set workbook DEs must be `domainType=AGGREGATE`.
3. Every new DE must include `aggregationType`, `valueType`, `zeroIsSignificant`, and `categoryCombo`.
4. Every new Program/DataSet row must include required booleans (for example `skipOffline`, `mobile`) explicitly.
5. Option-backed fields must define option sets first, then DE reference.
6. Import order should respect dependencies:
   - `optionSets/options` -> `dataElements` -> `program/programStages/programStageDataElements` OR `dataSets/dataSetElements/sections`.
7. Use metadata dry-run first:
   - `POST /api/metadata?importMode=VALIDATE&importStrategy=CREATE_AND_UPDATE`

