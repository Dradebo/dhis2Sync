# IPDCF User Manual

Date: 2026-03-12
Tool: Individual Patient Data Collection Form
Stage UID: `tT75nSXNpoz`
Form UID: `i0YZ6nO0lVd`

## Current live layout

- The form is grouped to follow the paper tool structure.
- Sections cover patient record, pregnancy history, most recent pregnancy, and ultrasound findings.
- The pregnancy-related ultrasound question now has its own yes/no field using the live `Yes/No` option set.
- Question `9c` is backed by live metadata fields for scan location and complication management across all seven complication rows.
- A program rule hides the ultrasound follow-up fields until question `9` is answered `Yes`.

## Data entry guidance

- Answer the pregnancy-related ultrasound question first.
- If the answer is `No`, the ultrasound follow-up fields should remain hidden.
- Complete `9a`, `9b`, `9c`, and `9d` only when the answer is `Yes` and ultrasound information is documented.
- In `9c`, use the standard DHIS2-rendered controls in each row.
- Leave `9c` blank when no ultrasound complication was documented.

- Question 9 controls the ultrasound follow-up block. If the answer is `No`, items `9a` to `9d` and the full `9c` complication table are hidden by program rule.

- In question `2f`, the planned and emergent cesarean detail rows stay hidden until a previous cesarean count is entered. The indication narrative rows appear only when the corresponding planned or emergent count is greater than `0`.

- Current live analytics include reviewed-record volume, ultrasound-use counts, pregnancy-related ultrasound counts, prenatal-visit averages, previous-pregnancy averages, previous-cesarean averages, and key current-pregnancy/delivery outcome counts.
