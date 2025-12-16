package models

import (
	"time"

	"github.com/google/uuid"
	"gorm.io/gorm"
)

// AuditMapping stores manual resolutions between source and destination objects.
type AuditMapping struct {
	ID        string    `gorm:"primaryKey" json:"id"`
	ProfileID string    `gorm:"index;not null" json:"profile_id"`
	ObjectType string   `gorm:"not null" json:"object_type"` // orgUnit or coc
	SourceID  string    `gorm:"index;not null" json:"source_id"`
	DestID    string    `gorm:"not null" json:"dest_id"`
	CreatedAt time.Time `json:"created_at"`
	UpdatedAt time.Time `json:"updated_at"`
}

// BeforeCreate ensures UUID is set.
func (m *AuditMapping) BeforeCreate(tx *gorm.DB) error {
	if m.ID == "" {
		m.ID = uuid.New().String()
	}
	return nil
}

// TableName sets table name for GORM.
func (AuditMapping) TableName() string {
	return "audit_mappings"
}
