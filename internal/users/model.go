package users

import "time"

type User struct {
	ID                 int64      `gorm:"primaryKey" json:"id"`
	RoleID             *int64     `json:"role_id,omitempty"`
	Username           string     `json:"username"`
	PasswordHash       string     `json:"-"`
	FirstName          *string    `json:"first_name,omitempty"`
	LastName           *string    `json:"last_name,omitempty"`
	Email              *string    `json:"email,omitempty"`
	SessionsValidAfter *time.Time `json:"-"`
	IsActive           bool       `json:"is_active"`
	IsSuperAdmin       bool       `json:"is_super_admin"`
}

type ListQuery struct {
	Search   string `form:"q"`
	IsActive *bool  `form:"is_active"`
	RoleID   *int64 `form:"role_id"`
	Page     int    `form:"page"`
	PerPage  int    `form:"per_page"`
}

type Page struct {
	Items []User `json:"items"`
	Total int64  `json:"total"`
}

type CreateInput struct {
	Username  string  `json:"username"`
	Password  string  `json:"password"`
	RoleID    *int64  `json:"role_id"`
	FirstName *string `json:"first_name"`
	LastName  *string `json:"last_name"`
	Email     *string `json:"email"`
	IsActive  *bool   `json:"is_active"`
}

type Patch struct {
	Username     *string `form:"username"`
	FirstName    *string `form:"first_name"`
	LastName     *string `form:"last_name"`
	Email        *string `form:"email"`
	IsActive     *bool   `form:"is_active"`
	SetFirstName bool    `form:"-"`
	SetLastName  bool    `form:"-"`
	SetEmail     bool    `form:"-"`
}
