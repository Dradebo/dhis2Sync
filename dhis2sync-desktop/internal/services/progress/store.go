package progress

import (
	"encoding/json"
	"log"

	"dhis2sync-desktop/internal/models"

	"gorm.io/gorm"
)

// CreateTask inserts a TaskProgress row with optional payload.
func CreateTask(db *gorm.DB, taskID, taskType, status string, progressValue int, messages []string, payload interface{}) error {
	payloadStr, err := marshalPayload(payload)
	if err != nil {
		return err
	}

	task := &models.TaskProgress{
		ID:       taskID,
		TaskType: taskType,
		Status:   status,
		Progress: progressValue,
		Messages: marshalMessages(messages),
		Payload:  payloadStr,
	}

	return db.Create(task).Error
}

// UpdateTask updates status/progress/messages.
func UpdateTask(db *gorm.DB, taskID, status string, progressValue int, message string) {
	var task models.TaskProgress
	if err := db.Where("id = ?", taskID).First(&task).Error; err != nil {
		return
	}

	if status != "" {
		task.Status = status
	}
	if progressValue >= 0 {
		task.Progress = progressValue
	}
	if message != "" {
		msgs := unmarshalMessages(task.Messages)
		msgs = append(msgs, message)
		task.Messages = marshalMessages(msgs)
	}

	if err := db.Save(&task).Error; err != nil {
		log.Printf("WARNING: failed to update task %s: %v", taskID, err)
	}
}

// SaveResults stores the provided result object as JSON.
func SaveResults(db *gorm.DB, taskID string, result interface{}) {
	if result == nil {
		return
	}

	data, err := json.Marshal(result)
	if err != nil {
		log.Printf("WARNING: failed to marshal results for task %s: %v", taskID, err)
		return
	}

	if err := db.Model(&models.TaskProgress{}).
		Where("id = ?", taskID).
		Update("results", string(data)).Error; err != nil {
		log.Printf("WARNING: failed to persist results for task %s: %v", taskID, err)
	}
}

func marshalPayload(payload interface{}) (string, error) {
	if payload == nil {
		return "", nil
	}
	data, err := json.Marshal(payload)
	if err != nil {
		return "", err
	}
	return string(data), nil
}

func marshalMessages(messages []string) string {
	if len(messages) == 0 {
		return "[]"
	}
	data, _ := json.Marshal(messages)
	return string(data)
}

func unmarshalMessages(data string) []string {
	if data == "" {
		return []string{}
	}

	var messages []string
	if err := json.Unmarshal([]byte(data), &messages); err != nil {
		return []string{}
	}
	return messages
}
