# Implied POCUS Indicators from Collection Tools

Date: 2026-03-11
Reference: latest form mappings in `pocus_form_alignment_matrix_2026-03-06T15-14-36Z.json`

Current indicators CSV is empty (headers only), so all entries below are clean additions.

## A) Trainee Journey (Tracker)

Use these if you want analytics at trainee level:

- `IND-TJ-PRESCORE-MEAN`  | Mean pre-test score
  - Numerator: `DE_PRE_SCORE`
  - Denominator: count of non-null `DE_PRE_SCORE`
- `IND-TJ-POSTSCORE-MEAN` | Mean post-test score
  - Numerator: `DE_POST_SCORE`
  - Denominator: count of non-null `DE_POST_SCORE`
- `IND-TJ-IMPROV-MEAN` | Mean absolute score change
  - Formula: `DE_POST_SCORE - DE_PRE_SCORE`
- `IND-TJ-HIGH-IMPROV` | Proportion with high improvement
  - Numerator: events where `(DE_POST_SCORE - DE_PRE_SCORE) >= 20`
  - Denominator: events with both scores present
- `IND-TJ-OSCE-PASS` | OSCE pass rate
  - Numerator: `DE_OSCE_RES = Pass`
  - Denominator: all OSCE events
- `IND-TJ-OSCE-MEAN` | Mean OSCE score
  - Numerator: `DE_OSCE_SCORE`
  - Denominator: non-null `DE_OSCE_SCORE`

## B) Course Assessment (Menti)

- `IND-CA-SAT-MEAN`
  - Mean of `DE_CRS_SAT`
- `IND-CA-SAT-P8`
  - Percentage of responses with `DE_CRS_SAT <= 2`

## C) Quantitative Midwife Survey

- `IND-QM-WF-MEAN` | Mean workflow score = mean(`DE_QMW_WF`)
- `IND-QM-CONF-MEAN` | Mean confidence score = mean(`DE_QMW_CONF`)
- `IND-QM-OVR-MEAN` | Mean overall score = mean(`DE_QMW_OVR`)
- `IND-QM-LOW-OVR`
  - Numerator: `DE_QMW_OVR <= 2`
  - Denominator: all non-null `DE_QMW_OVR`
- `IND-QM-CHANGE-POS`
  - Numerator: fields where `POCUS - Midwife: POCUS changed management frequency` indicates positive change
  - Denominator: total survey events

## D) Quantitative Patient Survey

- `IND-QP-EXP-MEAN` | Mean patient experience score = mean(`DE_QPT_EXP`)
- `IND-QP-UND-MEAN` | Mean understanding score = mean(`DE_QPT_UND`)
- `IND-QP-OVR-MEAN` | Mean overall score = mean(`DE_QPT_OVR`)
- `IND-QP-LOW-OVR` | Proportion `DE_QPT_OVR <= 2`
- `IND-QP-SAT-CARE`
  - Mean `POCUS - Patient: Satisfaction with care today`
- `IND-QP-SAT-SCAN`
  - Mean `POCUS - Patient: Satisfaction with ultrasound today`

## E) Qualitative Tools

- `IND-QLM-THEME-FREQ`
  - Frequency of `DE_QMW_THEME`
- `IND-QLP-THEME-FREQ`
  - Frequency of `DE_QPT_THEME`
- `IND-QL-NEG-RATIO`
  - Proportion negative sentiment from both `DE_QMW_SENT` and `DE_QPT_SENT`

## F) Individual Patient DCF (embedded in forms and rule-driven)

- `IND-IP-CARE-OUTCOME`
  - PHR outcome distribution counts by `DE_HIST_OUT`
- `IND-IP-COMP-DIST`
  - Complication distribution from `DE_HIST_COMP`
- `IND-IP-PHU-USE`
  - Proportion with `DE_HIST_POCUS = Yes`
- `IND-IP-PRETERM-FRAC`
  - Requires full paper-fidelity capture fields for preterm subgroup (currently not fully decomposed in lean model)

## G) Datasets (Aggregate)

### Maternity Ward Logbook

- `IND-MAT-CS-RATE`
  - `DE_MAT_CS / (DE_MAT_SVD + DE_MAT_CS + DE_MAT_AST)`
- `IND-MAT-PPH-RATE`
  - `DE_MAT_PPH / (DE_MAT_SVD + DE_MAT_CS + DE_MAT_AST)`
- `IND-MAT-NICU-RATE`
  - `DE_MAT_NICU / (DE_MAT_SVD + DE_MAT_CS + DE_MAT_AST)`

### Ultrasound Logbook (lean model)

- `IND-US-SCAN-RATE`
  - `DE_US_SCAN`
- `IND-US-COMP-RATE`
  - `DE_US_COMP / DE_US_SCAN`
- `IND-US-INT-RATE`
  - `DE_US_INT / DE_US_SCAN`

## H) Indicators that are currently blocked by lean model gaps

These are implied by source tools but need expanded DE structure or additional event variables:

- Planned vs emergent cesarean by specific indication (multiple lines in source maternity logbook)
- Scan-specific referral pathway by facility and destination details
- Complication matrix by type across ANC vs maternity sections in full US logbook layout
- Preterm deliveries, multiple gestation, and referral urgency rates at event-level where source form has finer granularity

Recommendation: classify the items above as phase-2, full-fidelity backlog indicators.

## Notes for implementation

- These indicators are aligned with tool semantics and can be added without changing existing DE capture.
- Derived fields (improvement, low score flags, pass status flags) should be implemented as indicator expressions where possible rather than separate stored DEs unless reporting architecture requires physical storage.
