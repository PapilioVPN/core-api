package audit

import (
	"encoding/json"
	"time"
)

type Event struct {
	ID            int64           `gorm:"primaryKey" json:"id"`
	ActorID       *int64          `json:"actor_id"`
	ActorUsername *string         `json:"actor_username"`
	ResourceType  string          `json:"resource_type"`
	ResourceID    int64           `json:"resource_id"`
	Action        string          `json:"action"`
	Before        json.RawMessage `gorm:"column:before_data;type:jsonb" json:"before"`
	After         json.RawMessage `gorm:"column:after_data;type:jsonb" json:"after"`
	CreatedAt     time.Time       `json:"created_at"`
}

func (Event) TableName() string { return "audit_events" }

type ListQuery struct {
	ActorID      *int64     `form:"actor_id"`
	ResourceType string     `form:"resource_type"`
	ResourceID   *int64     `form:"resource_id"`
	Action       string     `form:"action"`
	From         *time.Time `form:"from" time_format:"2006-01-02T15:04:05Z07:00"`
	Until        *time.Time `form:"until" time_format:"2006-01-02T15:04:05Z07:00"`
	Page         int        `form:"page"`
	PerPage      int        `form:"per_page"`
}

type Page struct {
	Items []Event `json:"items"`
	Total int64   `json:"total"`
}
