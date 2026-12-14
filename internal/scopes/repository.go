package scopes

import (
	"context"
	_ "embed"
	"errors"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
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

type Repository struct {
	db *pgxpool.Pool
}

func NewRepository(db *pgxpool.Pool) *Repository {
	return &Repository{db: db}
}

func (r *Repository) Create(ctx context.Context, in CreateInput) (Scope, error) {
	scope, err := scanScope(r.db.QueryRow(ctx, createSQL, in.Key, in.Title, in.Description, in.IsActive))
	var databaseError *pgconn.PgError
	if errors.As(err, &databaseError) && databaseError.ConstraintName == "tbl_scopes_key_key" {
		return Scope{}, ErrKeyInUse
	}
	return scope, err
}

func (r *Repository) Get(ctx context.Context, id int64) (Scope, error) {
	return scanScope(r.db.QueryRow(ctx, getSQL, id))
}

func (r *Repository) Update(ctx context.Context, id int64, in UpdateInput) (Scope, error) {
	return scanScope(r.db.QueryRow(ctx, updateSQL, id, in.Title, in.SetDescription, in.Description, in.IsActive))
}

func (r *Repository) Delete(ctx context.Context, id int64) (Scope, error) {
	scope, err := scanScope(r.db.QueryRow(ctx, deleteSQL, id))
	var databaseError *pgconn.PgError
	if errors.As(err, &databaseError) && databaseError.ConstraintName == "tbl_role_scopes_scope_id_fkey" {
		return Scope{}, ErrAssigned
	}
	return scope, err
}

func scanScope(row pgx.Row) (Scope, error) {
	var scope Scope
	err := row.Scan(&scope.ID, &scope.Key, &scope.Title, &scope.Description, &scope.IsActive,
		&scope.CreatedAt, &scope.UpdatedAt)
	if errors.Is(err, pgx.ErrNoRows) {
		return Scope{}, ErrNotFound
	}
	return scope, err
}
