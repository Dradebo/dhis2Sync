# DHIS2 Program Architecture Reference

## Mandatory Reading for DHIS2 Application Development

This document captures the fundamental architectural differences between DHIS2's three program types. **Mixing patterns across these models causes severe usability issues** - forms become unrecognizable to users familiar with DHIS2, and core functionality like program rules fails to work.

**This document must be consulted before implementing any DHIS2 data capture functionality.**

---

## Table of Contents

1. [The Three Program Types](#part-1-the-three-dhis2-program-types)
2. [Critical Architectural Differences](#part-2-critical-architectural-differences)
3. [Program Rules - The Dynamic Form Engine](#part-3-program-rules)
4. [Correct Implementation Patterns](#part-4-correct-implementation-patterns)
5. [Anti-Patterns to Avoid](#part-5-anti-patterns-to-avoid)
6. [Quick Reference Card](#part-6-quick-reference-card)
7. [Android SDK Specifics](#part-7-android-sdk-specifics)

---

## Part 1: The Three DHIS2 Program Types

### 1.1 Aggregate Programs (Datasets)

**Purpose**: Collect summarized facility-level data for a reporting period.

**Data Model**:
```
Dataset Instance = OrgUnit + Period + Attribute Option Combo
    └── Data Values (disaggregated by Category Option Combos)
```

| Aspect | Aggregate Programs |
|--------|-------------------|
| **Identity** | Facility + Time Period (not individual people) |
| **Disaggregation** | Category Option Combos (age/sex breakdowns) |
| **Data Collection** | Periodic reporting (monthly, quarterly) |
| **Workflow** | Submit → Approve → Lock |
| **Dynamic Behavior** | Validation Rules (server-side checks) |
| **Example** | Monthly facility report with male/female < 5 / 5+ breakdowns |

**What Makes Aggregate Unique**:
- Data is **pre-aggregated** at entry time (totals, not individual records)
- **Category Option Combos (COCs)** define disaggregation dimensions
- No concept of "person" or "case" being tracked
- **Validation Rules** check data relationships after submission

---

### 1.2 Tracker Programs (Programs with Registration)

**Purpose**: Track individuals longitudinally across multiple encounters/events.

**Data Model**:
```
Tracked Entity Instance (TEI) = The person/case being tracked
    └── Enrollment = Registration in a specific program
        ├── Tracked Entity Attributes (demographics - persists across enrollments)
        └── Events = Activities/encounters (organized by program stages)
            └── Data Elements = Event-specific data captured
```

| Aspect | Tracker Programs |
|--------|-----------------|
| **Identity** | Individual person (TEI with unique attributes) |
| **Disaggregation** | NONE at data entry - disaggregate during analysis |
| **Data Collection** | Encounter-based (when events happen) |
| **Workflow** | Enrollment lifecycle + stage completion |
| **Dynamic Behavior** | **Program Rules** (client-side, real-time) |
| **Example** | Antenatal care: Patient enrolled → ANC Visit 1 → ANC Visit 2 → Delivery |

**What Makes Tracker Unique**:
- **TEI + Enrollment + Events** hierarchy (three-level data model)
- **Program Stages** define the workflow sequence (can be repeatable or single)
- **Tracked Entity Attributes** are demographics that persist across enrollments
- **Data Elements** are collected per event (not per enrollment)
- **Program Rules** provide real-time form dynamics (show/hide/calculate)

---

### 1.3 Event Programs (Programs without Registration)

**Purpose**: Capture standalone events without tracking individuals long-term.

**Data Model**:
```
Event = Single activity/occurrence
    └── Data Elements = Event data
```

| Aspect | Event Programs |
|--------|---------------|
| **Identity** | Single event (no persistent person record) |
| **Disaggregation** | NONE - flat data elements |
| **Data Collection** | When events occur |
| **Workflow** | Event status (active → completed) |
| **Dynamic Behavior** | **Program Rules** (client-side, real-time) |
| **Example** | Case investigation, incident reporting, one-time screening |

**What Makes Event Programs Unique**:
- **No TEI or Enrollment** - just standalone events
- **No person tracking** - each event is independent
- **Program Rules** still apply (show/hide fields, calculations)
- Often includes **GPS coordinates** for location tagging

---

## Part 2: Critical Architectural Differences

### 2.1 Category Option Combos - AGGREGATE ONLY

**This is the most commonly violated principle.**

| Program Type | Uses Category Option Combos? | Why |
|--------------|------------------------------|-----|
| Aggregate (Datasets) | **YES** | Data is pre-disaggregated at entry |
| Tracker Programs | **NO** | Individual-level data; disaggregate in analytics |
| Event Programs | **NO** | Standalone events; no disaggregation needed |

**Incorrect Pattern**:
```kotlin
// WRONG: Applying COC to tracker/event data
categoryOptionCombo = de.categoryCombo()?.uid() ?: "HllvX50cXC0"
```

**Why This Is Wrong**:
- Tracker/Event data elements don't have category combos at the data value level
- The SDK may return a default combo, but it should NOT be stored with event data
- Disaggregation in tracker/event happens during reporting/analytics, not at capture

---

### 2.2 Dynamic Form Behavior Comparison

| Mechanism | Used In | Trigger | Purpose |
|-----------|---------|---------|---------|
| **Program Rules** | Tracker + Event | Real-time (client) | Show/hide fields, calculate values, set mandatory, warnings |
| **Validation Rules** | Aggregate only | On submission (server) | Data quality checks between values |
| **Implied Categories** | Custom workaround | Display only | Visual grouping (not a DHIS2 standard concept) |

**Critical Insight**: If your tracker/event forms don't respond to user input (fields don't show/hide dynamically, calculated values don't appear), **program rules are not being evaluated**.

---

### 2.3 Data Hierarchy Visualization

```
┌─────────────────────────────────────────────────────────────────────┐
│ AGGREGATE (Datasets)                                                 │
│ ─────────────────────                                               │
│ Dataset Instance                                                     │
│ └── Data Values                                                      │
│     ├── Value 1 (DataElement + COC: Male <5)                        │
│     ├── Value 2 (DataElement + COC: Female <5)                      │
│     ├── Value 3 (DataElement + COC: Male 5+)                        │
│     └── Value 4 (DataElement + COC: Female 5+)                      │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│ TRACKER (Programs with Registration)                                 │
│ ────────────────────────────────────                                │
│ Tracked Entity Instance (TEI)                                        │
│ ├── Attributes (Name, DOB, ID Number - persist across enrollments)  │
│ └── Enrollment (in Program A)                                        │
│     ├── Enrollment Attributes (if any)                              │
│     ├── Event 1 (Program Stage: Initial Assessment)                 │
│     │   └── Data Elements (no COC!)                                 │
│     ├── Event 2 (Program Stage: Follow-up Visit)                    │
│     │   └── Data Elements (no COC!)                                 │
│     └── Event 3 (Program Stage: Outcome)                            │
│         └── Data Elements (no COC!)                                 │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│ EVENT (Programs without Registration)                                │
│ ─────────────────────────────────────                               │
│ Event (standalone)                                                   │
│ └── Data Elements (no COC!)                                         │
│     ├── Data Element 1: Value                                       │
│     ├── Data Element 2: Value                                       │
│     └── Data Element 3: Value                                       │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Part 3: Program Rules

### 3.1 What Program Rules Do

Program rules make tracker/event forms **dynamic and intelligent**:

| Rule Action | Effect | Example |
|-------------|--------|---------|
| `HIDEFIELD` | Hide a field based on condition | Hide "pregnancy details" if sex is male |
| `SHOWFIELD` | Show a previously hidden field | Show "other" text field when "Other" selected |
| `ASSIGN` | Calculate and populate a field | BMI = weight / (height^2) |
| `SETMANDATORYFIELD` | Make a field required | Require reason when "Referred" is selected |
| `SHOWWARNING` | Display warning (doesn't block) | "Age seems unusually high" |
| `SHOWERROR` | Display error (blocks completion) | "End date cannot be before start date" |
| `HIDESECTION` | Hide entire form section | Hide "Pregnancy" section for males |
| `DISPLAYTEXT` | Show calculated/dynamic text | "Days since enrollment: 45" |

### 3.2 When Rules Must Evaluate

| Trigger | What Should Happen |
|---------|-------------------|
| **Form Load** | Evaluate rules based on existing data (enrollment attributes, previous events) |
| **Field Value Change** | Re-evaluate rules when user modifies a field |
| **On Completion** | Evaluate error-on-complete rules before allowing completion |

### 3.3 If Rules Don't Evaluate, Forms Will:
- Show ALL fields regardless of conditions
- Not calculate any values automatically
- Not enforce mandatory fields based on conditions
- Not display contextual warnings or errors
- **Be unrecognizable to users who know the program**

### 3.4 Rule Engine Flow

```
User Input (field blur)
         │
         ▼
┌─────────────────────────┐
│ evaluateProgramRules()  │
├─────────────────────────┤
│ 1. Fetch program rules  │
│ 2. Fetch rule variables │
│ 3. Fetch constants      │
│ 4. Build RuleEngine     │
│    Context              │
│ 5. Create RuleEvent     │
│    with current data    │
│ 6. Evaluate rules       │
└───────────┬─────────────┘
            │
            ▼
┌─────────────────────────┐
│ applyRuleEffects()      │
├─────────────────────────┤
│ • Update hidden fields  │
│ • Apply calculated vals │
│ • Set mandatory status  │
│ • Display warnings/errs │
└───────────┬─────────────┘
            │
            ▼
      UI Re-renders
```

---

## Part 4: Correct Implementation Patterns

### 4.1 Tracker Program Implementation

```kotlin
class TrackerEnrollmentViewModel {

    // Step 1: Find or Create Tracked Entity Instance
    suspend fun findOrCreateTrackedEntity(
        trackedEntityTypeId: String,
        searchAttributes: List<AttributeValue>
    ): String {
        // Search first to avoid duplicates
        val existing = d2.trackedEntityModule()
            .trackedEntityInstanceQuery()
            .byTrackedEntityType().eq(trackedEntityTypeId)
            // Add attribute filters...
            .get().await()

        return existing.firstOrNull()?.uid()
            ?: d2.trackedEntityModule()
                .trackedEntityInstances()
                .blockingAdd(/* projection */)
    }

    // Step 2: Create Enrollment (TEI must exist first)
    suspend fun createEnrollment(
        teiId: String,
        programId: String,
        orgUnitId: String,
        enrollmentDate: Date
    ): String {
        return d2.enrollmentModule()
            .enrollments()
            .blockingAdd(
                EnrollmentCreateProjection.builder()
                    .trackedEntityInstance(teiId)
                    .program(programId)
                    .organisationUnit(orgUnitId)
                    .build()
            )
    }

    // Step 3: Create Events within Enrollment
    suspend fun createEvent(
        enrollmentId: String,
        programStageId: String,
        eventDate: Date
    ): String {
        return d2.eventModule()
            .events()
            .blockingAdd(
                EventCreateProjection.builder()
                    .enrollment(enrollmentId)
                    .programStage(programStageId)
                    // No categoryOptionCombo needed!
                    .build()
            )
    }
}
```

### 4.2 Event Program Implementation

```kotlin
class EventCaptureViewModel {

    // Standalone events - no TEI, no enrollment
    suspend fun createEvent(
        programId: String,
        programStageId: String,
        orgUnitId: String,  // REQUIRED for standalone events
        eventDate: Date
    ): String {
        return d2.eventModule()
            .events()
            .blockingAdd(
                EventCreateProjection.builder()
                    .program(programId)
                    .programStage(programStageId)
                    .organisationUnit(orgUnitId)
                    // enrollment is NULL for standalone events
                    // No categoryOptionCombo!
                    .build()
            )
    }

    // CRITICAL: Must evaluate program rules
    fun onFieldBlur(dataElementId: String) {
        viewModelScope.launch {
            evaluateProgramRules()  // <-- REQUIRED
        }
    }

    private suspend fun evaluateProgramRules() {
        // Build rule context and evaluate
        // Apply effects to form state
    }
}
```

### 4.3 Aggregate Dataset Implementation

```kotlin
class DatasetEntryViewModel {

    // Data values ARE disaggregated by Category Option Combo
    suspend fun saveDataValue(
        dataElementId: String,
        categoryOptionComboId: String,  // COC is REQUIRED
        periodId: String,
        orgUnitId: String,
        value: String
    ) {
        d2.dataValueModule()
            .dataValues()
            .value(
                periodId,
                orgUnitId,
                dataElementId,
                categoryOptionComboId,
                attributeOptionComboId
            )
            .blockingSet(value)
    }

    // Validation rules are checked on submission (server-side)
    suspend fun submitDataset(): ValidationResult {
        // No client-side program rules - use validation rules on server
    }
}
```

---

## Part 5: Anti-Patterns to Avoid

### 5.1 Never Apply COCs to Tracker/Event Data

```kotlin
// WRONG
TrackedEntityDataValue(
    dataElement = "abc",
    categoryOptionCombo = "default",  // NO!
    value = "123"
)

// CORRECT
TrackedEntityDataValue(
    dataElement = "abc",
    value = "123"
    // No COC - tracker doesn't use them
)
```

### 5.2 Never Skip Program Rule Evaluation

```kotlin
// WRONG - Rules exist but never called
fun initializeEvent() {
    loadDataElements()
    loadExistingValues()
    // Missing: evaluateProgramRules()
    emitState()
}

// CORRECT
fun initializeEvent() {
    loadDataElements()
    loadExistingValues()
    evaluateProgramRules()  // MUST call
    emitState()
}
```

### 5.3 Never Use Blocking SDK Calls in Coroutines

```kotlin
// WRONG - Blocks the coroutine thread, causes ANR
val data = d2.someModule().query().blockingGet()

// CORRECT - Suspends properly
val data = d2.someModule().query().get().await()
```

### 5.4 Never Name Repositories Misleadingly

```kotlin
// WRONG - Confusing name
interface DatasetInstancesRepository {
    fun getTrackerEnrollments()  // Tracker in a "Dataset" repo?
}

// CORRECT - Clear naming
interface ProgramInstancesRepository {
    fun getDatasetInstances()
    fun getTrackerEnrollments()
    fun getEventInstances()
}
```

---

## Part 6: Quick Reference Card

| Question | Aggregate | Tracker | Event |
|----------|:---------:|:-------:|:-----:|
| Uses Category Option Combos? | YES | NO | NO |
| Has Tracked Entity Instance? | NO | YES | NO |
| Has Enrollment? | NO | YES | NO |
| Uses Program Rules? | NO | YES | YES |
| Uses Validation Rules? | YES | NO | NO |
| Disaggregates at data entry? | YES | NO | NO |
| Tracks individuals? | NO | YES | NO |
| Has Program Stages? | NO | YES | YES (usually 1) |
| Requires OrgUnit at event? | N/A | From enrollment | YES |

---

## Part 7: Android SDK Specifics

### 7.1 Rule Engine Library

The DHIS2 Android SDK includes a separate rule engine library for offline evaluation:

```kotlin
// Required imports
import org.hisp.dhis.rules.RuleEngineContext
import org.hisp.dhis.rules.models.*

// Build rule engine context
val context = RuleEngineContext.builder()
    .rules(rules)
    .ruleVariables(variables)
    .constantsValue(constants)
    .build()

// Create rule event from current form state
val ruleEvent = RuleEvent.create(
    eventUid,
    programStageId,
    status,
    eventDate,
    dueDate,
    orgUnitId,
    orgUnitCode,
    dataValues,
    programStageName,
    completedDate
)

// Evaluate
val effects = context.toEngineBuilder()
    .events(listOf(ruleEvent))
    .build()
    .evaluate(ruleEvent)
    .call()
```

### 7.2 Android vs Web Expression Differences

The Android rule engine is **stricter** than the web version:

| Issue | Web Behavior | Android Behavior | Solution |
|-------|--------------|------------------|----------|
| Boolean math | 0/1 (can add) | true/false only | Use if/then |
| Integer division | 4/3 = 1.33 | 4/3 = 1 | Use 4.0/3.0 |
| Text concatenation | `+` works | `+` fails | Use `d2:concatenate()` |
| Null handling | Lenient | Strict | Use `d2:hasValue()` |

### 7.3 Performance Considerations

- Evaluate rules on **field blur**, not every keystroke
- Cache rule context if rules haven't changed
- Handle StackOverflow for complex expressions gracefully
- Consider debouncing rapid input changes

---

## Document History

| Date | Author | Changes |
|------|--------|---------|
| 2026-01-21 | Architecture Team | Initial creation based on codebase analysis |

---

## See Also

- [DHIS2 Developer Documentation](https://docs.dhis2.org/en/develop/develop.html)
- [DHIS2 Android SDK Documentation](https://docs.dhis2.org/en/develop/developing-with-the-android-sdk/about-this-guide.html)
- [Program Rules Documentation](https://docs.dhis2.org/en/use/user-guides/dhis-core-version-master/configuring-the-system/programs.html#about_program_rules)
