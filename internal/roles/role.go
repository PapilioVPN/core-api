package roles

import (
	"errors"
	"time"
)

var ErrNotFound = errors.New("role not found")

type Role struct {
	ID          int64     `json:"id"`
	Key         string    `json:"key"`
	Title       string    `json:"title"`
	Description *string   `json:"description"`
	IsActive    bool      `json:"is_active"`
	CreatedAt   time.Time `json:"created_at"`
	UpdatedAt   time.Time `json:"updated_at"`
}

type ScopePermission struct {
	ScopeID     int64  `json:"scope_id"`
	Key         string `json:"key"`
	Title       string `json:"title"`
	IsActive    bool   `json:"is_active"`
	Permissions int16  `json:"permissions"`
}

type Details struct {
	Role
	Scopes []ScopePermission `json:"scopes"`
}

type CreateInput struct {
	Key         string
	Title       string
	Description *string
	IsActive    bool
}

type UpdateInput struct {
	Title       string
	Description *string
	IsActive    bool
}

type Filter struct {
	Title    string
	IsActive *bool
}
