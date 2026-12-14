package users

import (
	"context"
	"errors"

	"github.com/goravel/framework/contracts/database/orm"
	goravelerrors "github.com/goravel/framework/errors"
	"github.com/jackc/pgx/v5/pgconn"
)

var (
	ErrUsernameTaken   = errors.New("username already exists")
	ErrNotFound        = errors.New("user not found")
	ErrRoleUnavailable = errors.New("role does not exist or is inactive")
	ErrUnavailable     = errors.New("user database is unavailable")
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

func (p Postgres) Find(ctx context.Context, id int64) (User, error) {
	var user User
	if p.db == nil {
		return user, ErrUnavailable
	}
	err := p.db.WithContext(ctx).Query().Where("id", id).FirstOrFail(&user)
	if errors.Is(err, goravelerrors.OrmRecordNotFound) {
		return user, ErrNotFound
	}
	return user, err
}

func (p Postgres) AssignRole(ctx context.Context, userID, roleID int64) error {
	if p.db == nil {
		return ErrUnavailable
	}
	query := p.db.WithContext(ctx).Query().Model(&User{}).Where("id", userID)
	result, err := query.Where("EXISTS (SELECT 1 FROM roles WHERE roles.id = ? AND roles.is_active)", roleID).
		Update("role_id", roleID)
	if err != nil {
		var conflict *pgconn.PgError
		if errors.As(err, &conflict) && conflict.Code == "23503" {
			return ErrRoleUnavailable
		}
		return err
	}
	if result.RowsAffected > 0 {
		return nil
	}

	exists, err := query.Exists()
	if err != nil {
		return err
	}
	if !exists {
		return ErrNotFound
	}
	return ErrRoleUnavailable
}
