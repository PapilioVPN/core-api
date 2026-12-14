package scopes

import (
	"errors"
	"time"
)

var (
	ErrNotFound  = errors.New("scope not found")
	ErrKeyInUse  = errors.New("scope key already exists")
	ErrAssigned  = errors.New("scope is assigned to a role")
	ErrEmptyEdit = errors.New("scope update contains no fields")
)

type Scope struct {
	ID          int64     `json:"id"`
	Key         string    `json:"key"`
	Title       string    `json:"title"`
	Description *string   `json:"description"`
	IsActive    bool      `json:"is_active"`
	CreatedAt   time.Time `json:"created_at"`
	UpdatedAt   time.Time `json:"updated_at"`
}

type CreateInput struct {
	Key         string
	Title       string
	Description *string
	IsActive    bool
}

type UpdateInput struct {
	Title          *string
	Description    *string
	SetDescription bool
	IsActive       *bool
}

type Filter struct {
	Title    string
	IsActive *bool
}
