package tracker

import (
	"fmt"
)

func mergeTrackedEntity(source, dest TrackerEntity) TrackerEntity {
	merged := dest
	if merged.TrackedEntity == "" {
		merged.TrackedEntity = source.TrackedEntity
	}
	if merged.TrackedEntityType == "" {
		merged.TrackedEntityType = source.TrackedEntityType
	}
	if merged.OrgUnit == "" {
		merged.OrgUnit = source.OrgUnit
	}

	merged.Attributes = mergeAttributes(source.Attributes, dest.Attributes)
	merged.Enrollments = mergeEnrollments(source.Enrollments, dest.Enrollments)

	return merged
}

func mergeAttributes(source, dest []TrackerAttribute) []TrackerAttribute {
	byAttr := make(map[string]TrackerAttribute, len(dest))
	for _, attr := range dest {
		if attr.Attribute == "" {
			continue
		}
		byAttr[attr.Attribute] = attr
	}

	for _, attr := range source {
		if attr.Attribute == "" {
			continue
		}
		if attr.Value != "" {
			byAttr[attr.Attribute] = attr
		} else if _, exists := byAttr[attr.Attribute]; !exists {
			byAttr[attr.Attribute] = attr
		}
	}

	out := make([]TrackerAttribute, 0, len(byAttr))
	for _, attr := range byAttr {
		out = append(out, attr)
	}
	return out
}

func mergeEnrollments(source, dest []TrackerEnrollment) []TrackerEnrollment {
	byKey := make(map[string]TrackerEnrollment, len(dest))
	for _, enr := range dest {
		key := enrollmentKey(enr)
		if key == "" {
			continue
		}
		byKey[key] = enr
	}

	for _, enr := range source {
		key := enrollmentKey(enr)
		if key == "" {
			continue
		}
		if existing, ok := byKey[key]; ok {
			merged := existing
			if merged.Program == "" {
				merged.Program = enr.Program
			}
			if merged.OrgUnit == "" {
				merged.OrgUnit = enr.OrgUnit
			}
			if merged.IncidentDate == "" {
				merged.IncidentDate = enr.IncidentDate
			}
			if merged.EnrollmentDate == "" {
				merged.EnrollmentDate = enr.EnrollmentDate
			}
			if merged.Status == "" {
				merged.Status = enr.Status
			}
			merged.Events = mergeEvents(enr.Events, existing.Events)
			byKey[key] = merged
		} else {
			byKey[key] = enr
		}
	}

	out := make([]TrackerEnrollment, 0, len(byKey))
	for _, enr := range byKey {
		out = append(out, enr)
	}
	return out
}

func mergeEvents(source, dest []TrackerEvent) []TrackerEvent {
	byKey := make(map[string]TrackerEvent, len(dest))
	for _, evt := range dest {
		key := eventKey(evt)
		if key == "" {
			continue
		}
		byKey[key] = evt
	}

	for _, evt := range source {
		key := eventKey(evt)
		if key == "" {
			continue
		}
		if existing, ok := byKey[key]; ok {
			merged := existing
			if merged.ProgramStage == "" {
				merged.ProgramStage = evt.ProgramStage
			}
			if merged.OrgUnit == "" {
				merged.OrgUnit = evt.OrgUnit
			}
			if merged.EventDate == "" {
				merged.EventDate = evt.EventDate
			}
			if merged.OccurredAt == "" {
				merged.OccurredAt = evt.OccurredAt
			}
			if merged.Status == "" {
				merged.Status = evt.Status
			}
			if merged.CompletedDate == "" {
				merged.CompletedDate = evt.CompletedDate
			}
			if merged.AttributeOptionCombo == "" {
				merged.AttributeOptionCombo = evt.AttributeOptionCombo
			}
			if merged.Coordinate == nil && evt.Coordinate != nil {
				merged.Coordinate = evt.Coordinate
			}
			if merged.Geometry == nil && evt.Geometry != nil {
				merged.Geometry = evt.Geometry
			}
			merged.DataValues = mergeDataValues(evt.DataValues, existing.DataValues)
			merged.Notes = mergeNotes(evt.Notes, existing.Notes)
			byKey[key] = merged
		} else {
			byKey[key] = evt
		}
	}

	out := make([]TrackerEvent, 0, len(byKey))
	for _, evt := range byKey {
		out = append(out, evt)
	}
	return out
}

func mergeDataValues(source, dest []DataValue) []DataValue {
	byElement := make(map[string]DataValue, len(dest))
	for _, dv := range dest {
		if dv.DataElement == "" {
			continue
		}
		byElement[dv.DataElement] = dv
	}

	for _, dv := range source {
		if dv.DataElement == "" {
			continue
		}
		if dv.Value != "" || dv.ProvidedElsewhere {
			byElement[dv.DataElement] = dv
		} else if _, exists := byElement[dv.DataElement]; !exists {
			byElement[dv.DataElement] = dv
		}
	}

	out := make([]DataValue, 0, len(byElement))
	for _, dv := range byElement {
		out = append(out, dv)
	}
	return out
}

func mergeNotes(source, dest []map[string]interface{}) []map[string]interface{} {
	seen := make(map[string]bool, len(dest))
	for _, note := range dest {
		key := noteKey(note)
		if key != "" {
			seen[key] = true
		}
	}

	out := make([]map[string]interface{}, 0, len(dest)+len(source))
	out = append(out, dest...)
	for _, note := range source {
		key := noteKey(note)
		if key == "" || !seen[key] {
			out = append(out, note)
			if key != "" {
				seen[key] = true
			}
		}
	}
	return out
}

func enrollmentKey(enr TrackerEnrollment) string {
	if enr.Enrollment != "" {
		return enr.Enrollment
	}
	if enr.Program == "" && enr.OrgUnit == "" && enr.EnrollmentDate == "" && enr.IncidentDate == "" {
		return ""
	}
	return fmt.Sprintf("%s|%s|%s|%s", enr.Program, enr.OrgUnit, enr.EnrollmentDate, enr.IncidentDate)
}

func eventKey(evt TrackerEvent) string {
	if evt.Event != "" {
		return evt.Event
	}
	if evt.ProgramStage == "" && evt.OrgUnit == "" && evt.EventDate == "" && evt.OccurredAt == "" {
		return ""
	}
	return fmt.Sprintf("%s|%s|%s|%s", evt.ProgramStage, evt.OrgUnit, evt.EventDate, evt.OccurredAt)
}

func noteKey(note map[string]interface{}) string {
	if note == nil {
		return ""
	}
	if val, ok := note["uid"].(string); ok && val != "" {
		return val
	}
	if val, ok := note["id"].(string); ok && val != "" {
		return val
	}
	if val, ok := note["note"].(string); ok && val != "" {
		if storedAt, ok := note["storedAt"].(string); ok && storedAt != "" {
			return fmt.Sprintf("%s|%s", val, storedAt)
		}
		return val
	}
	return ""
}
