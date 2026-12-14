package roles

import (
	"context"
	"errors"

	"github.com/goravel/framework/contracts/database/db"
	"github.com/goravel/framework/contracts/database/orm"
	goravelerrors "github.com/goravel/framework/errors"
	"github.com/jackc/pgx/v5/pgconn"
)

var (
	ErrUnavailable = errors.New("role database is unavailable")
	ErrNotFound    = errors.New("role or scope assignment not found")
	ErrKeyTaken    = errors.New("role key already exists")
	ErrScopeBound  = errors.New("scope is already assigned to the role")
	ErrReference   = errors.New("role or scope does not exist")
	ErrInUse       = errors.New("role is assigned to a user")
)

type Postgres struct {
	db orm.Orm
}

func NewPostgres(db orm.Orm) Postgres {
	return Postgres{db: db}
}

func (p Postgres) List(ctx context.Context, input ListQuery) (Page, error) {
	if p.db == nil {
		return Page{}, ErrUnavailable
	}
	query := p.db.WithContext(ctx).Query().Model(&Role{}).OrderBy("key")
	if input.Search != "" {
		query = query.Where(
			"(strpos(lower(key), lower(?)) > 0 OR strpos(lower(title), lower(?)) > 0)",
			input.Search, input.Search,
		)
	}
	if input.IsActive != nil {
		query = query.Where("is_active", *input.IsActive)
	}
	result := Page{Items: []Role{}}
	err := query.Paginate(input.Page, input.PerPage, &result.Items, &result.Total)
	return result, err
}

func (p Postgres) Find(ctx context.Context, id int64) (Role, error) {
	var role Role
	if p.db == nil {
		return role, ErrUnavailable
	}
	err := p.db.WithContext(ctx).Query().Where("id", id).FirstOrFail(&role)
	if errors.Is(err, goravelerrors.OrmRecordNotFound) {
		return role, ErrNotFound
	}
	return role, err
}

func (p Postgres) Create(ctx context.Context, role *Role) error {
	if p.db == nil {
		return ErrUnavailable
	}
	err := p.db.WithContext(ctx).Query().Create(role)
	var conflict *pgconn.PgError
	if errors.As(err, &conflict) && conflict.ConstraintName == "roles_key_unique" {
		return ErrKeyTaken
	}
	return err
}

func (p Postgres) Update(ctx context.Context, id int64, patch Patch) error {
	if p.db == nil {
		return ErrUnavailable
	}
	columns := map[string]any{}
	if patch.Title != nil {
		columns["title"] = *patch.Title
	}
	if patch.SetDescription {
		columns["description"] = patch.Description
	}
	if patch.IsActive != nil {
		columns["is_active"] = *patch.IsActive
	}
	result, err := p.db.WithContext(ctx).Query().Model(&Role{}).Where("id", id).Update(columns)
	return mutationResult(result, err)
}

func (p Postgres) Delete(ctx context.Context, id int64) error {
	if p.db == nil {
		return ErrUnavailable
	}
	result, err := p.db.WithContext(ctx).Query().Where("id", id).Delete(&Role{})
	var conflict *pgconn.PgError
	if errors.As(err, &conflict) && conflict.Code == "23503" {
		return ErrInUse
	}
	return mutationResult(result, err)
}

type roleScope struct {
	RoleID      int64 `gorm:"primaryKey;autoIncrement:false"`
	ScopeID     int64 `gorm:"primaryKey;autoIncrement:false"`
	Permissions Permission
}

type grantRow struct {
	ScopeID  int64
	Key      string
	Title    string
	IsActive bool
	Mask     Permission `gorm:"column:permissions"`
}

func (p Postgres) Grants(ctx context.Context, roleID int64) ([]grantRow, error) {
	if p.db == nil {
		return nil, ErrUnavailable
	}
	rows := []grantRow{}
	err := p.db.WithContext(ctx).Query().Table("role_scopes").
		Join("JOIN scopes ON scopes.id = role_scopes.scope_id").
		Where("role_scopes.role_id", roleID).
		Select("role_scopes.scope_id", "role_scopes.permissions", "scopes.key", "scopes.title", "scopes.is_active").
		OrderBy("scope_id").
		Get(&rows)
	return rows, err
}

func (p Postgres) AttachScope(ctx context.Context, roleID, scopeID int64, mask Permission) error {
	if p.db == nil {
		return ErrUnavailable
	}
	err := p.db.WithContext(ctx).Query().Create(&roleScope{RoleID: roleID, ScopeID: scopeID, Permissions: mask})
	var conflict *pgconn.PgError
	if errors.As(err, &conflict) {
		switch conflict.Code {
		case "23503":
			return ErrReference
		case "23505":
			return ErrScopeBound
		}
	}
	return err
}

func (p Postgres) UpdateScope(ctx context.Context, roleID, scopeID int64, mask Permission) error {
	if p.db == nil {
		return ErrUnavailable
	}
	result, err := p.db.WithContext(ctx).Query().Model(&roleScope{}).
		Where("role_id", roleID).Where("scope_id", scopeID).Update("permissions", mask)
	return mutationResult(result, err)
}

func (p Postgres) DetachScope(ctx context.Context, roleID, scopeID int64) error {
	if p.db == nil {
		return ErrUnavailable
	}
	result, err := p.db.WithContext(ctx).Query().Where("role_id", roleID).Where("scope_id", scopeID).Delete(&roleScope{})
	return mutationResult(result, err)
}

func (p Postgres) Allows(ctx context.Context, roleID int64, scope string, permission Permission) (bool, error) {
	if p.db == nil {
		return false, ErrUnavailable
	}
	return p.db.WithContext(ctx).Query().Table("role_scopes").
		Join("JOIN roles ON roles.id = role_scopes.role_id").
		Join("JOIN scopes ON scopes.id = role_scopes.scope_id").
		Where("role_scopes.role_id", roleID).
		Where("roles.is_active", true).
		Where("scopes.key", scope).
		Where("scopes.is_active", true).
		Where("(role_scopes.permissions & ?) = ?", permission, permission).
		Exists()
}

func mutationResult(result *db.Result, err error) error {
	if err != nil {
		return err
	}
	if result.RowsAffected == 0 {
		return ErrNotFound
	}
	return nil
}
