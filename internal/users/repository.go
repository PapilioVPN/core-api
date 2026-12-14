package users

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
	//go:embed sql/assign_role.sql
	assignRoleSQL string
	//go:embed sql/active_super_admins.sql
	activeSuperAdminsSQL string
	//go:embed sql/revoke_sessions.sql
	revokeSessionsSQL string
	//go:embed sql/read_password.sql
	readPasswordSQL string
	//go:embed sql/update_password.sql
	updatePasswordSQL string
)

type database interface {
	Exec(context.Context, string, ...any) (pgconn.CommandTag, error)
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

func (r *Repository) assignRole(ctx context.Context, id, roleID int64) (User, error) {
	return scanUser(r.db.QueryRow(ctx, assignRoleSQL, id, roleID))
}

func (r *Repository) activeSuperAdmins(ctx context.Context) (int64, error) {
	var count int64
	err := r.db.QueryRow(ctx, activeSuperAdminsSQL).Scan(&count)
	return count, err
}

func (r *Repository) revokeSessions(ctx context.Context, id int64) error {
	_, err := r.db.Exec(ctx, revokeSessionsSQL, id)
	return err
}

func (r *Repository) passwordHash(ctx context.Context, id int64) (*string, error) {
	var hash *string
	err := r.db.QueryRow(ctx, readPasswordSQL, id).Scan(&hash)
	if errors.Is(err, pgx.ErrNoRows) {
		return nil, ErrNotFound
	}
	return hash, err
}

func (r *Repository) updatePassword(ctx context.Context, id int64, hash string) (User, error) {
	return scanUser(r.db.QueryRow(ctx, updatePasswordSQL, id, hash))
}
