# IPDCF Metadata Maintenance SOP

Date: 2026-03-11
Tool: Individual Patient Data Collection Form

## Scope

- Maintain the custom form so it stays aligned to the paper abstraction tool.
- Preserve question numbering, grouping, and nested structure.
- Keep the `9c` matrix bound to live scan-location and complication-management metadata fields.

## Current live constraints

- The stage now includes the `9c` scan-location and management fields.
- There is still no stored yes/no field for question `9`.

## Change rules

- Back up the live `dataEntryForm` and program-stage links before every edit.
- Do not flatten grouped sections.
- Keep `9c` rows mapped to the existing live DEs and option sets.
- If a question `9` yes/no DE is added later, place it above `9a` and update any related program rules.

- Maintain the `2f` dependency chain carefully: `2f` total previous cesareans controls the visibility of `2f.i`, `2f.i.a`, `2f.ii`, and `2f.ii.a`; the narrative rows depend on the corresponding planned/emergent counts being greater than `0`.
