# POCUS - Quantitative Patient Survey User Manual

## Current live structure
- Program ID: `fkKwvjpL9lL`
- Stage ID: `u8uTN2UL2cC`
- Form ID: `SqSumwABrtB`
- Data elements: `52`
- Program rules: `7`
- Program indicators: `6`

## Data entry notes
- Previous-pregnancy detail fields hide when `First pregnancy` is `Yes`.
- Prior-ultrasound detail fields hide when `Had ultrasound in previous pregnancies` is not `Yes`.
- Referral detail fields hide when `Referred from another facility` is not `Yes`.
- `Still worried after scan` hides unless `Worried scan may harm baby` is `Yes`.
- `Concern described` hides unless `Ultrasound results told` indicates something abnormal.
- Belief question `31` is a single parent item with `31a` and `31b` beneath it.

- The live form now uses explicit entry-field markup across all questions, not raw DHIS2 tokens.
