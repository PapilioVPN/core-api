package users

type User struct {
	ID           int64  `gorm:"primaryKey" json:"id"`
	RoleID       *int64 `json:"role_id,omitempty"`
	Username     string `json:"username"`
	PasswordHash string `json:"-"`
	IsActive     bool   `json:"is_active"`
	IsSuperAdmin bool   `json:"is_super_admin"`
}
