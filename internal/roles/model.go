package roles

type Role struct {
	ID          int64   `gorm:"primaryKey" json:"id"`
	Key         string  `json:"key"`
	Title       string  `json:"title"`
	Description *string `json:"description"`
	IsActive    bool    `json:"is_active"`
}

type ListQuery struct {
	Search   string `form:"q"`
	IsActive *bool  `form:"is_active"`
	Page     int    `form:"page"`
	PerPage  int    `form:"per_page"`
}

type Page struct {
	Items []Role `json:"items"`
	Total int64  `json:"total"`
}

type CreateInput struct {
	Key         string  `json:"key"`
	Title       string  `json:"title"`
	Description *string `json:"description"`
	IsActive    *bool   `json:"is_active"`
}

type Patch struct {
	Title          *string `form:"title"`
	Description    *string `form:"description"`
	SetDescription bool    `form:"-"`
	IsActive       *bool   `form:"is_active"`
}

type Detail struct {
	Role
	Scopes []Grant `json:"scopes"`
}

type Grant struct {
	ScopeID     int64    `json:"scope_id"`
	Key         string   `json:"key"`
	Title       string   `json:"title"`
	IsActive    bool     `json:"is_active"`
	Permissions []string `json:"permissions"`
}

type Permission int16

const (
	Read Permission = 1 << iota
	Create
	Update
	Delete
)

var permissionNames = [...]string{"read", "create", "update", "delete"}
