package grants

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
