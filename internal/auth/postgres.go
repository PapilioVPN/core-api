package auth

import (
	"context"
	_ "embed"
	"errors"
	"time"

	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/PapilioVPN/core-api/internal/users"
	"github.com/goravel/framework/contracts/database/orm"
	goravelerrors "github.com/goravel/framework/errors"
)

//go:embed sql/rotate.sql
var rotateSQL string

type Postgres struct {
	db orm.Orm
}

func NewPostgres(db orm.Orm) Postgres { return Postgres{db: db} }

func (p Postgres) Create(ctx context.Context, session Session, login audit.Event) error {
	return p.db.WithContext(ctx).Transaction(func(tx orm.Query) error {
		if err := tx.Create(&session); err != nil {
			return err
		}
		return tx.Create(&login)
	})
}

func (p Postgres) Rotate(ctx context.Context, refreshHash string, next Session) (time.Time, error) {
	var row struct{ ExpiresAt time.Time }
	err := p.db.WithContext(ctx).Query().Raw(rotateSQL, next.AccessKey, next.RefreshHash, refreshHash).Scan(&row)
	if err == nil && row.ExpiresAt.IsZero() {
		return time.Time{}, ErrUnauthenticated
	}
	return row.ExpiresAt, err
}

func (p Postgres) Delete(ctx context.Context, refreshHash string) error {
	_, err := p.db.WithContext(ctx).Query().Where("refresh_hash", refreshHash).Delete(&Session{})
	return err
}

func (p Postgres) User(ctx context.Context, accessKey string) (users.User, error) {
	var user users.User
	err := p.db.WithContext(ctx).Query().Model(&users.User{}).
		Select("users.*").
		Join("JOIN auth_sessions ON auth_sessions.user_id = users.id").
		Where("auth_sessions.access_key", accessKey).
		Where("auth_sessions.expires_at > statement_timestamp()").
		Where("users.is_active", true).
		Where("(users.sessions_valid_after IS NULL OR users.sessions_valid_after <= auth_sessions.created_at)").
		FirstOrFail(&user)
	if errors.Is(err, goravelerrors.OrmRecordNotFound) {
		return users.User{}, ErrUnauthenticated
	}
	return user, err
}
