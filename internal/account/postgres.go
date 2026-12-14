package account

import (
	"context"
	"errors"
	"time"

	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/PapilioVPN/core-api/internal/users"
	"github.com/goravel/framework/contracts/database/orm"
)

var ErrCredentialChanged = errors.New("account credentials changed")

type Postgres struct {
	db orm.Orm
}

func NewPostgres(db orm.Orm) Postgres {
	return Postgres{db: db}
}

func (p Postgres) ChangePassword(ctx context.Context, id int64, previous, next string, cutoff time.Time) error {
	return audit.Transaction(ctx, p.db, func(tx orm.Query) error {
		result, err := tx.Model(&users.User{}).Where("id", id).Where("is_active", true).
			Where("password_hash", previous).Update(map[string]any{
			"password_hash": next, "sessions_valid_after": cutoff,
		})
		if err == nil && result.RowsAffected == 0 {
			return ErrCredentialChanged
		}
		return err
	})
}
