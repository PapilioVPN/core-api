package roles

import (
	"context"
	_ "embed"
	"errors"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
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
	Begin(context.Context) (pgx.Tx, error)
	Query(context.Context, string, ...any) (pgx.Rows, error)
	QueryRow(context.Context, string, ...any) pgx.Row
	Exec(context.Context, string, ...any) (pgconn.CommandTag, error)
}

type Repository struct {
	db database
}

func NewRepository(db database) *Repository {
	return &Repository{db: db}
}

func (r *Repository) Create(ctx context.Context, in CreateInput) (Role, error) {
	return scanRole(r.db.QueryRow(ctx, createSQL, in.Key, in.Title, in.Description, in.IsActive))
}

func (r *Repository) Get(ctx context.Context, id int64) (Role, error) {
	return scanRole(r.db.QueryRow(ctx, getSQL, id))
}

func (r *Repository) Update(ctx context.Context, id int64, in UpdateInput) (Role, error) {
	return scanRole(r.db.QueryRow(ctx, updateSQL, id, in.Title, in.Description, in.IsActive))
}

func (r *Repository) Delete(ctx context.Context, id int64) (Role, error) {
	return scanRole(r.db.QueryRow(ctx, deleteSQL, id))
}

func scanRole(row pgx.Row) (Role, error) {
	var role Role
	err := row.Scan(&role.ID, &role.Key, &role.Title, &role.Description, &role.IsActive,
		&role.CreatedAt, &role.UpdatedAt)
	if errors.Is(err, pgx.ErrNoRows) {
		return Role{}, ErrNotFound
	}
	return role, err
}

//go:embed sql/ensure.sql
var ensureSQL string

//go:embed sql/by_key.sql
var byKeySQL string

func (r *Repository) Ensure(ctx context.Context, in CreateInput) (Role, error) {
	_, err := r.db.Exec(ctx, ensureSQL, in.Key, in.Title, in.Description, in.IsActive)
	if err != nil {
		return Role{}, err
	}
	return scanRole(r.db.QueryRow(ctx, byKeySQL, in.Key))
}
