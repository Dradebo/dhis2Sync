# Program Rules Manifest (Lean Skip Logic)

Date: 2026-03-05
Instance: `https://dev-dhis2.seedglobalhealth.org`

## Summary

- Program rule variables: `15`
- Program rules: `15`
- Program rule actions: `84`

## Program Rule Variables

### POCUS - Individual Patient Data Collection Form (`sRT2req8SUi`)

- `PRV_IP_FIRST_PREGNANCY` -> `POCUS - Patient: First pregnancy` (`vS19AKfhbNI`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`BOOLEAN`
- `PRV_IP_HAD_PRIOR_ULTRASOUND` -> `POCUS - Patient: Had ultrasound in previous pregnancies` (`Ex5shgqYTqj`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`TEXT`
- `PRV_IP_PREV_NEED_CS` -> `POCUS - Patient: Previous condition: Needed cesarean section` (`sjZBgRAdx06`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`TRUE_ONLY`
- `PRV_IP_PREV_OTHER_COMP` -> `POCUS - Patient: Previous condition: Other complication` (`csB2iEj0LF5`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`TRUE_ONLY`
- `PRV_IP_REF_FROM_FACILITY` -> `POCUS - Patient: Referred from another facility` (`wQVGeYMLlDq`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`TEXT`
- `PRV_IP_US_RESULT_TOLD` -> `POCUS - Patient: Ultrasound results told` (`waV4vVj6IIg`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`TEXT`
- `PRV_IP_WORRIED_HARM` -> `POCUS - Patient: Worried scan may harm baby` (`JO0zC81s1is`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`BOOLEAN`

### POCUS - Quantitative Patient Survey (`fkKwvjpL9lL`)

- `PRV_QP_FIRST_PREGNANCY` -> `POCUS - Patient: First pregnancy` (`vS19AKfhbNI`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`BOOLEAN`
- `PRV_QP_HAD_PRIOR_ULTRASOUND` -> `POCUS - Patient: Had ultrasound in previous pregnancies` (`Ex5shgqYTqj`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`TEXT`
- `PRV_QP_PREV_NEED_CS` -> `POCUS - Patient: Previous condition: Needed cesarean section` (`sjZBgRAdx06`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`TRUE_ONLY`
- `PRV_QP_PREV_OTHER_COMP` -> `POCUS - Patient: Previous condition: Other complication` (`csB2iEj0LF5`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`TRUE_ONLY`
- `PRV_QP_REF_FROM_FACILITY` -> `POCUS - Patient: Referred from another facility` (`wQVGeYMLlDq`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`TEXT`
- `PRV_QP_US_RESULT_TOLD` -> `POCUS - Patient: Ultrasound results told` (`waV4vVj6IIg`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`TEXT`
- `PRV_QP_WORRIED_HARM` -> `POCUS - Patient: Worried scan may harm baby` (`JO0zC81s1is`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`BOOLEAN`

### POCUS - Quantitative Midwife Survey (`qd0vN0vV8G1`)

- `PRV_QM_CURRENT_USE_FREQUENCY` -> `POCUS - Midwife: Current POCUS use frequency` (`UU1DatgAJTn`), source=`DATAELEMENT_NEWEST_EVENT_PROGRAM`, valueType=`TEXT`

## Program Rules and Actions

### POCUS - Individual Patient Data Collection Form (`sRT2req8SUi`)

- Rule: `IPDCF Hide cesarean reason when no prior cesarean` (`cXsDXFQWmgf`)
  Condition: `#{PRV_IP_PREV_NEED_CS} != true`
  Actions: `1` `HIDEFIELD`
- Rule: `IPDCF Hide concern description when result not abnormal` (`cqOX5sls3zH`)
  Condition: `#{PRV_IP_US_RESULT_TOLD} != 'POCUS_ULTRASOUND_RESULTS__POCUS_ULTRASOUND_RESULTS_SOMETHING_WAS_ABNORMAL'`
  Actions: `1` `HIDEFIELD`
- Rule: `IPDCF Hide other complication description when not selected` (`cn7RHuZeAmh`)
  Condition: `#{PRV_IP_PREV_OTHER_COMP} != true`
  Actions: `1` `HIDEFIELD`
- Rule: `IPDCF Hide previous pregnancy block when first pregnancy` (`cD7qeIwkghQ`)
  Condition: `#{PRV_IP_FIRST_PREGNANCY} == true`
  Actions: `24` `HIDEFIELD`
- Rule: `IPDCF Hide prior ultrasound detail when no prior ultrasound` (`cxAih7eocgn`)
  Condition: `#{PRV_IP_HAD_PRIOR_ULTRASOUND} != 'POCUS_REFERRAL_STATUS__POCUS_REFERRAL_STATUS_YES'`
  Actions: `9` `HIDEFIELD`
- Rule: `IPDCF Hide referral details when not referred` (`cMX6HBrb3ha`)
  Condition: `#{PRV_IP_REF_FROM_FACILITY} != 'POCUS_REFERRAL_STATUS__POCUS_REFERRAL_STATUS_YES'`
  Actions: `2` `HIDEFIELD`
- Rule: `IPDCF Hide still worried when not worried about harm` (`cGjGkTClIsZ`)
  Condition: `#{PRV_IP_WORRIED_HARM} != true`
  Actions: `1` `HIDEFIELD`

### POCUS - Quantitative Patient Survey (`fkKwvjpL9lL`)

- Rule: `QPAT Hide cesarean reason when no prior cesarean` (`cjfsosVzpbs`)
  Condition: `#{PRV_QP_PREV_NEED_CS} != true`
  Actions: `1` `HIDEFIELD`
- Rule: `QPAT Hide concern description when result not abnormal` (`cmivzHRZ7b9`)
  Condition: `#{PRV_QP_US_RESULT_TOLD} != 'POCUS_ULTRASOUND_RESULTS__POCUS_ULTRASOUND_RESULTS_SOMETHING_WAS_ABNORMAL'`
  Actions: `1` `HIDEFIELD`
- Rule: `QPAT Hide other complication description when not selected` (`cG9dxMgWwb6`)
  Condition: `#{PRV_QP_PREV_OTHER_COMP} != true`
  Actions: `1` `HIDEFIELD`
- Rule: `QPAT Hide previous pregnancy block when first pregnancy` (`cZJ0fcoBeko`)
  Condition: `#{PRV_QP_FIRST_PREGNANCY} == true`
  Actions: `24` `HIDEFIELD`
- Rule: `QPAT Hide prior ultrasound detail when no prior ultrasound` (`cAT0qwfaobV`)
  Condition: `#{PRV_QP_HAD_PRIOR_ULTRASOUND} != 'POCUS_REFERRAL_STATUS__POCUS_REFERRAL_STATUS_YES'`
  Actions: `9` `HIDEFIELD`
- Rule: `QPAT Hide referral details when not referred` (`cDLJaQvCBzy`)
  Condition: `#{PRV_QP_REF_FROM_FACILITY} != 'POCUS_REFERRAL_STATUS__POCUS_REFERRAL_STATUS_YES'`
  Actions: `2` `HIDEFIELD`
- Rule: `QPAT Hide still worried when not worried about harm` (`coY7k3463fR`)
  Condition: `#{PRV_QP_WORRIED_HARM} != true`
  Actions: `1` `HIDEFIELD`

### POCUS - Quantitative Midwife Survey (`qd0vN0vV8G1`)

- Rule: `QMID Hide finding frequency and management impact when current use is never` (`cbe3PBzR4M3`)
  Condition: `#{PRV_QM_CURRENT_USE_FREQUENCY} == 'POCUS_CURRENT_USE_FREQUENCY__POCUS_CURRENT_USE_FREQUENCY_NEVER'`
  Actions: `6` `HIDEFIELD`
