## POCUS DHIS2 Metadata Plan

Date: February 27, 2026  
Scope: Map the 11 POCUS tools into DHIS2 metadata assets, aligned with `docs/dhis2-standards-guardrails.md`.

---

## 1. High-Level Modeling Strategy

- **Tracker vs Aggregate split**
  - **Tracker / Event programs (WITH_REGISTRATION / WITHOUT_REGISTRATION)**
    - Trainee journey and outcomes (pre/post tests, OSCE, course feedback)
    - Individual qualitative/quantitative surveys (midwife/patient)
    - Individual patient data collection form
  - **Aggregate data sets (AGGREGATE)**
    - Maternity Ward Logbook (pre/post intervention)
    - Ultrasound Logbook (post intervention summary)

- **Guardrails applied (from `dhis2-standards-guardrails.md`)**
  - All **event/tracker DEs**: `domainType=TRACKER`, with `aggregationType`, `valueType`, `zeroIsSignificant`, `categoryCombo` set.
  - All **aggregate DEs**: `domainType=AGGREGATE`.
  - Programs: `programType` set explicitly (`WITH_REGISTRATION` or `WITHOUT_REGISTRATION`), required booleans (`skipOffline`, etc.) made explicit.
  - Import order: `optionSets/options` → `dataElements` → `trackedEntityAttributes` → `programs/programStages/programStageDataElements` → `dataSets/dataSetElements/sections`.

---

## 2. Tool → DHIS2 Artifact Mapping

### 2.1 Trainee Tools (4)

1. **Demographic Sheet**
   - **DHIS2 artifact**: Tracker program **stage** within a **WITH_REGISTRATION** program.
   - **Program**: `POCUS Trainee Journey` (WITH_REGISTRATION)
   - **Program stages**:
     - Stage A: `Enrollment & Demographics`
   - **Tracked Entity Type**: `Clinical Trainee`
   - **Key TET attributes** (TEAs):
     - Trainee ID, name, cadre, facility, cohort, contact information.
   - **ProgramStageDataElements**:
     - Demographic variables that change less often but are better modeled as stage DEs (e.g. baseline characteristics at enrollment).

2. **OSCE Evaluation Form**
   - **DHIS2 artifact**: Program stage in the same `POCUS Trainee Journey` program.
   - **Program stage**: `OSCE Evaluation`
   - **programType**: WITH_REGISTRATION (linked to trainee TEI).
   - **Data elements**:
     - OSCE station scores, pass/fail flags, assessor ID, date of evaluation.

3. **Pretest / Post-test**
   - **DHIS2 artifact**: Two program stages in `POCUS Trainee Journey`.
   - **Program stages**:
     - `Pre-test`
     - `Post-test`
   - **Note**: Same question bank → either:
     - Reuse the same DEs across both stages with separate events, OR
     - Use stage-specific DEs but maintain shared `code` conventions.
   - **Data elements**:
     - Question items (e.g. Q1…Qn), total score, completion flag.

4. **Course Assessment (student feedback)**
   - **DHIS2 artifact**: Another program stage in `POCUS Trainee Journey`.
   - **Program stage**: `Course Feedback`
   - **Data elements**:
     - Likert-scale ratings (content, trainer, logistics, etc.), free-text comments.

**Result:** All 4 trainee tools live in a single **tracker program** `POCUS Trainee Journey` with multiple stages, sharing the same `Clinical Trainee` TEI.

---

### 2.2 Midwife / Patient Surveys (4)

5. **Qualitative Midwife Survey**
6. **Qualitative Patient Survey**
7. **Quantitative Midwife Survey**
8. **Quantitative Patient Survey**

**Modeling choice:** Individual-level **event programs (WITHOUT_REGISTRATION)**, separated by respondent type for clearer analysis.

- **Programs**
  - `POCUS Midwife Qualitative Feedback` (WITHOUT_REGISTRATION)
  - `POCUS Patient Qualitative Feedback` (WITHOUT_REGISTRATION)
  - `POCUS Midwife Quantitative Survey` (WITHOUT_REGISTRATION)
  - `POCUS Patient Quantitative Survey` (WITHOUT_REGISTRATION)

- **Program stages**
  - Each program uses a **single stage** (e.g. `Qualitative Interview`, `Quantitative Survey`).

- **Tracked Entity Type**
  - Not required (WITHOUT_REGISTRATION), but we will still include DEs for:
    - Pseudonymous respondent ID
    - Facility / ward
    - Date of interview/survey

- **Data elements**
  - **Qualitative tools**:
    - Free-text fields, coded themes (boolean/multi-select via option sets).
  - **Quantitative tools**:
    - Likert-scale DEs (valueType=INTEGER or TEXT with option sets), summary scores.

---

### 2.3 Patient Outcome Abstraction Tools (3)

9. **Maternity Ward Logbook**
   - **DHIS2 artifact**: Aggregate **data set**.
   - **Data set**: `POCUS Maternity Ward Summary`
   - **Period type**: Likely `MONTHLY` (confirm with implementation team).
   - **Data elements** (AGGREGATE):
     - Number of births by delivery method.
     - Number of postpartum hemorrhage cases.
     - Number of NICU admissions.
   - **Sections**:
     - `Deliveries`, `Complications`, `Outcomes`.

10. **Ultrasound Logbook**
    - **DHIS2 artifact**: Aggregate **data set**.
    - **Data set**: `POCUS Ultrasound Summary`
    - **Period type**: `MONTHLY` (or `QUARTERLY` depending on reporting cadence).
    - **Data elements**:
      - Number of POCUS scans performed.
      - Counts of key complications detected and interventions triggered.

11. **Individual Patient Data Collection Form**
    - **DHIS2 artifact**: **Tracker program** for pregnant patients.
    - **Program**: `POCUS Patient Ultrasound Journey` (WITH_REGISTRATION)
    - **Tracked Entity Type**: `Pregnant Woman`
    - **Program stages** (initial suggestion):
      - `Baseline History` (demographics, history)
      - `Ultrasound Visit` (one or more repeatable stages per scan)
      - `Outcome Follow-up`
    - **Data elements**:
      - Detailed pregnancy history, risk factors, scan findings, outcomes.

---

## 3. Concrete Metadata Artifacts To Produce

This uses the extracted workbook CSVs in `docs/seed-extracted/POCUS workbook_xlsx_xml/*.csv` as working tables.

### 3.1 Tracked Entity Types & Attributes

- **TETs**
  - `Clinical Trainee`
  - `Pregnant Woman`

- **Tracked Entity Attributes (TEAs)**
  - Clinical Trainee: id, name, cadre, facility, cohort, contact.
  - Pregnant Woman: patient ID, age, parity, gravidity, facility, consent.

**Action:** Populate/clean `Tracked Entity Attributes.csv` to align with the above, ensuring `valueType`, `aggregationType=NONE`, and `unique` flags where needed.

### 3.2 Programs & Program Stages

- **Programs to define in `Program.csv`**
  - `POCUS Trainee Journey` (WITH_REGISTRATION, TET=Clinical Trainee)
  - `POCUS Midwife Qualitative Feedback` (WITHOUT_REGISTRATION)
  - `POCUS Patient Qualitative Feedback` (WITHOUT_REGISTRATION)
  - `POCUS Midwife Quantitative Survey` (WITHOUT_REGISTRATION)
  - `POCUS Patient Quantitative Survey` (WITHOUT_REGISTRATION)
  - `POCUS Patient Ultrasound Journey` (WITH_REGISTRATION, TET=Pregnant Woman)

- **Program stages to define in `Program stages.csv`**
  - For `POCUS Trainee Journey`:
    - `Enrollment & Demographics`
    - `Pre-test`
    - `Post-test`
    - `OSCE Evaluation`
    - `Course Feedback`
  - For survey programs: one stage each (`Qualitative Interview`, `Quantitative Survey`).
  - For patient journey:
    - `Baseline History`
    - `Ultrasound Visit` (repeatable=true)
    - `Outcome Follow-up`

**Action:** Flesh out rows in `Program.csv` and `Program stages.csv`, respecting required fields from guardrails (programType, repeatable, minDaysFromStart, etc.).

### 3.3 Data Elements & Option Sets

- **Data Elements**
  - Use `Data Elements.csv`:
    - Set `Domain Type` to `TRACKER` for all tracker/event DEs; `AGGREGATE` for logbook DEs.
    - Set `Value Type`, `Aggregation Type`, `zeroIsSignificant`, `Form Name`, `code`.

- **Option Sets**
  - Use `OptionSets.csv` for:
    - Likert scales (e.g. 1–5 satisfaction scores).
    - Categorical OSCE ratings, complication types, etc.

**Action:** Define and link option sets for all categorical questions before linking DEs to stages/datasets.

### 3.4 Data Sets & Sections

- **Data sets** (likely in a new/augmented workbook sheet, not yet fully present):
  - `POCUS Maternity Ward Summary`
  - `POCUS Ultrasound Summary`

**Action:**  
Create or extend a `Data Sets` sheet mirroring DHIS2 schema:
  - Define periodType, categoryCombo, mobile, openFuturePeriods, sections.
  - Map DEs from `Data Elements.csv` into these data sets.

---

## 4. Import Package & Ordering

Planned import ordering for the final DHIS2 metadata package:

1. **OptionSets & Options**
2. **TrackedEntityTypes & TrackedEntityAttributes**
3. **DataElements** (tracker + aggregate)
4. **Programs, ProgramStages & ProgramStageDataElements**
5. **DataSets, DataSetElements & Sections**

All imports should:

- Use `importMode=VALIDATE` for the first run (dry-run).
- Use `importStrategy=CREATE_AND_UPDATE`.
- Respect `domainType` separation between tracker and aggregate DEs.

---

## 5. Immediate Next Work Items

1. **Finalize TEI & program list** in `Program.csv` and `Tracked Entity Attributes.csv` using the mapping above.
2. **Enumerate concrete DEs** for each of the 11 tools into `Data Elements.csv`, tagging each with:
   - `Domain Type` (`TRACKER` or `AGGREGATE`), `Value Type`, `Aggregation Type`, `zeroIsSignificant`.
3. **Wire stages to DEs** in `Program stages.csv` (programStageDataElements linkage), especially for:
   - Trainee stages (pre/post/OSCE/feedback).
   - Survey stages.
   - Patient journey stages.
4. **Define aggregate data sets** for the two logbooks (new sheet if needed) and map DEs.
5. **Export a JSON metadata bundle** from the workbook and test dry-run import against a DHIS2 2.42+ sandbox.

