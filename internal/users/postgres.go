package users

import (
	"context"
	"errors"

	"github.com/goravel/framework/contracts/database/orm"
	"github.com/jackc/pgx/v5/pgconn"
)

var (
	ErrUsernameTaken = errors.New("username already exists")
	ErrUnavailable   = errors.New("user database is unavailable")
)

type Postgres struct {
	db orm.Orm
}

func NewPostgres(db orm.Orm) Postgres {
	return Postgres{db: db}
}

func (p Postgres) Create(ctx context.Context, user *User) error {
	if p.db == nil {
		return ErrUnavailable
	}
	err := p.db.WithContext(ctx).Query().Create(user)
	var duplicate *pgconn.PgError
	if errors.As(err, &duplicate) && duplicate.ConstraintName == "users_username_unique" {
		return ErrUsernameTaken
	}
	return err
}

func (p Postgres) FindByUsername(ctx context.Context, username string) (User, error) {
	var user User
	if p.db == nil {
		return user, ErrUnavailable
	}
	err := p.db.WithContext(ctx).Query().Where("username", username).FirstOrFail(&user)
	return user, err
}
