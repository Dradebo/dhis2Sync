package tracker

import (
	"encoding/json"
	"fmt"
	"log"

	"dhis2sync-desktop/internal/api"
)

const trackerFields = "trackedEntity,trackedEntityType,orgUnit,attributes[attribute,value],enrollments[enrollment,program,orgUnit,incidentDate,enrollmentDate,status,events[event,programStage,orgUnit,eventDate,occurredAt,status,completedDate,attributeOptionCombo,coordinate,geometry,dataValues[dataElement,value,providedElsewhere],notes]]"

func fetchTrackerEntities(client *api.Client, programID, orgUnit, startDate, endDate string, page, pageSize int) ([]TrackerEntity, int, error) {
	params := map[string]string{
		"program":          programID,
		"orgUnit":          orgUnit,
		"ouMode":           "DESCENDANTS",
		"includeAllEvents": "true",
		"fields":           trackerFields,
		"page":             fmt.Sprintf("%d", page),
		"pageSize":         fmt.Sprintf("%d", pageSize),
		"totalPages":       "true",
	}
	if startDate != "" {
		params["occurredAfter"] = startDate
	}
	if endDate != "" {
		params["occurredBefore"] = endDate
	}

	resp, err := client.Get("/api/tracker/trackedEntities", params)
	if err != nil {
		return nil, 0, err
	}
	if !resp.IsSuccess() {
		return nil, 0, fmt.Errorf("tracker entities fetch failed: HTTP %d", resp.StatusCode())
	}

	var payload struct {
		TrackedEntities []TrackerEntity `json:"trackedEntities"`
		Instances       []TrackerEntity `json:"instances"`
		PageCount       int             `json:"pageCount"`
		Pager           struct {
			PageCount int `json:"pageCount"`
		} `json:"pager"`
	}

	if err := json.Unmarshal(resp.Body(), &payload); err != nil {
		return nil, 0, fmt.Errorf("failed to parse tracker entities: %w", err)
	}

	if len(payload.TrackedEntities) == 0 && page == 1 {
		body := resp.Body()
		snippet := string(body)
		if len(snippet) > 500 {
			snippet = snippet[:500] + "..."
		}
		log.Printf("[Tracker] No tracked entities for program=%s orgUnit=%s occurredAfter=%s occurredBefore=%s page=%d pageSize=%d respBytes=%d body=%s",
			programID, orgUnit, startDate, endDate, page, pageSize, len(body), snippet)
	}

	if len(payload.TrackedEntities) == 0 && len(payload.Instances) > 0 {
		payload.TrackedEntities = payload.Instances
	}

	pageCount := payload.PageCount
	if pageCount == 0 {
		pageCount = payload.Pager.PageCount
	}
	if pageCount == 0 {
		pageCount = 1
	}

	return payload.TrackedEntities, pageCount, nil
}

func fetchTrackerEntityDetail(client *api.Client, teiID string) (*TrackerEntity, error) {
	if teiID == "" {
		return nil, fmt.Errorf("missing trackedEntity id")
	}
	params := map[string]string{
		"fields":           trackerFields,
		"includeAllEvents": "true",
	}

	resp, err := client.Get(fmt.Sprintf("/api/tracker/trackedEntities/%s", teiID), params)
	if err != nil {
		return nil, err
	}
	if !resp.IsSuccess() {
		return nil, fmt.Errorf("tracker entity lookup failed: HTTP %d", resp.StatusCode())
	}

	var entity TrackerEntity
	if err := json.Unmarshal(resp.Body(), &entity); err != nil {
		return nil, fmt.Errorf("failed to parse tracker entity: %w", err)
	}

	return &entity, nil
}

func fetchProgramType(client *api.Client, programID string) (string, error) {
	if programID == "" {
		return "", fmt.Errorf("missing program id")
	}

	params := map[string]string{
		"fields": "programType,displayName",
	}

	resp, err := client.Get(fmt.Sprintf("/api/programs/%s", programID), params)
	if err != nil {
		return "", err
	}
	if !resp.IsSuccess() {
		return "", fmt.Errorf("program lookup failed: HTTP %d", resp.StatusCode())
	}

	var payload struct {
		ProgramType string `json:"programType"`
	}

	if err := json.Unmarshal(resp.Body(), &payload); err != nil {
		return "", fmt.Errorf("failed to parse program type: %w", err)
	}

	return payload.ProgramType, nil
}
