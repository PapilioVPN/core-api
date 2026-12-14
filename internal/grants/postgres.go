package grants

import (
	"context"
	"errors"

	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/goravel/framework/contracts/database/db"
	"github.com/goravel/framework/contracts/database/orm"
	"github.com/jackc/pgx/v5/pgconn"
)

var (
	ErrUnavailable = errors.New("grant database is unavailable")
	ErrNotFound    = errors.New("scope assignment not found")
	ErrScopeBound  = errors.New("scope is already assigned to the role")
	ErrReference   = errors.New("role or scope does not exist")
)

type Postgres struct {
	db orm.Orm
}

func NewPostgres(db orm.Orm) Postgres {
	return Postgres{db: db}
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

func (p Postgres) ListForRole(ctx context.Context, roleID int64) ([]grantRow, error) {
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

func (p Postgres) Attach(ctx context.Context, roleID, scopeID int64, mask Permission) error {
	if p.db == nil {
		return ErrUnavailable
	}
	err := audit.Transaction(ctx, p.db, func(tx orm.Query) error {
		return tx.Create(&roleScope{RoleID: roleID, ScopeID: scopeID, Permissions: mask})
	})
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

func (p Postgres) Update(ctx context.Context, roleID, scopeID int64, mask Permission) error {
	if p.db == nil {
		return ErrUnavailable
	}
	return audit.Transaction(ctx, p.db, func(tx orm.Query) error {
		result, err := tx.Model(&roleScope{}).Where("role_id", roleID).Where("scope_id", scopeID).Update("permissions", mask)
		return checkWrite(result, err)
	})
}

func (p Postgres) Detach(ctx context.Context, roleID, scopeID int64) error {
	if p.db == nil {
		return ErrUnavailable
	}
	return audit.Transaction(ctx, p.db, func(tx orm.Query) error {
		result, err := tx.Where("role_id", roleID).Where("scope_id", scopeID).Delete(&roleScope{})
		return checkWrite(result, err)
	})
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

func checkWrite(result *db.Result, err error) error {
	if err != nil {
		return err
	}
	if result.RowsAffected == 0 {
		return ErrNotFound
	}
	return nil
}
