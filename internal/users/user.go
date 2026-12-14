package users

import (
	"errors"
	"time"
)

var ErrNotFound = errors.New("user not found")

type User struct {
	ID           int64     `json:"id"`
	FirstName    string    `json:"first_name"`
	LastName     string    `json:"last_name"`
	Username     string    `json:"username"`
	Email        *string   `json:"email"`
	RoleID       int64     `json:"role_id"`
	IsActive     bool      `json:"is_active"`
	IsSuperAdmin bool      `json:"is_super_admin"`
	CreatedAt    time.Time `json:"created_at"`
	UpdatedAt    time.Time `json:"updated_at"`
}

type CreateInput struct {
	FirstName    string
	LastName     string
	Username     string
	Email        *string
	RoleID       int64
	IsActive     bool
	IsSuperAdmin bool
	PasswordHash *string
}

type UpdateInput struct {
	FirstName    string
	LastName     string
	Username     string
	Email        *string
	RoleID       int64
	IsActive     bool
	IsSuperAdmin bool
}

type Filter struct {
	Query    string
	RoleID   *int64
	IsActive *bool
}
