package users

import (
	"context"
	_ "embed"
	"errors"

	"github.com/jackc/pgx/v5"
)

var (
	//go:embed sql/create.sql
	createSQL string
	//go:embed sql/get.sql
	getSQL string
	//go:embed sql/update.sql
	updateSQL string
	//go:embed sql/delete.sql
	deleteSQL string
)

type database interface {
	Query(context.Context, string, ...any) (pgx.Rows, error)
	QueryRow(context.Context, string, ...any) pgx.Row
}

type Repository struct {
	db database
}

func NewRepository(db database) *Repository {
	return &Repository{db: db}
}

func (r *Repository) Create(ctx context.Context, in CreateInput) (User, error) {
	return scanUser(r.db.QueryRow(ctx, createSQL, in.FirstName, in.LastName, in.Username, in.Email,
		in.RoleID, in.IsActive, in.IsSuperAdmin, in.PasswordHash))
}

func (r *Repository) Get(ctx context.Context, id int64) (User, error) {
	return scanUser(r.db.QueryRow(ctx, getSQL, id))
}

func (r *Repository) Update(ctx context.Context, id int64, in UpdateInput) (User, error) {
	return scanUser(r.db.QueryRow(ctx, updateSQL, id, in.FirstName, in.LastName, in.Username,
		in.Email, in.RoleID, in.IsActive, in.IsSuperAdmin))
}

func (r *Repository) Delete(ctx context.Context, id int64) (User, error) {
	return scanUser(r.db.QueryRow(ctx, deleteSQL, id))
}

func scanUser(row pgx.Row) (User, error) {
	var user User
	err := row.Scan(&user.ID, &user.FirstName, &user.LastName, &user.Username, &user.Email,
		&user.RoleID, &user.IsActive, &user.IsSuperAdmin, &user.CreatedAt, &user.UpdatedAt)
	if errors.Is(err, pgx.ErrNoRows) {
		return User{}, ErrNotFound
	}
	return user, err
}
