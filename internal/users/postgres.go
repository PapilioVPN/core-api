package users

import (
	"context"
	"errors"
	"time"

	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/goravel/framework/contracts/database/db"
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
	tx orm.Query
}

func NewPostgres(db orm.Orm) Postgres {
	return Postgres{db: db}
}

func (p Postgres) Create(ctx context.Context, user *User) error {
	if p.db == nil {
		return ErrUnavailable
	}
	err := p.query(ctx).Create(user)
	if foreignKey(err) {
		return ErrRoleUnavailable
	}
	return userWriteError(err)
}

func (p Postgres) FindByUsername(ctx context.Context, username string) (User, error) {
	var user User
	if p.db == nil {
		return user, ErrUnavailable
	}
	err := p.query(ctx).Where("username", username).FirstOrFail(&user)
	return user, err
}

func (p Postgres) Find(ctx context.Context, id int64) (User, error) {
	var user User
	if p.db == nil {
		return user, ErrUnavailable
	}
	err := p.query(ctx).Where("id", id).FirstOrFail(&user)
	if errors.Is(err, goravelerrors.OrmRecordNotFound) {
		return user, ErrNotFound
	}
	return user, err
}

func (p Postgres) AssignRole(ctx context.Context, userID, roleID int64) error {
	if p.db == nil {
		return ErrUnavailable
	}
	query := p.query(ctx).Model(&User{}).Where("id", userID)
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

func (p Postgres) query(ctx context.Context) orm.Query {
	if p.tx != nil {
		return p.tx
	}
	return p.db.WithContext(ctx).Query()
}

func (p Postgres) Transaction(ctx context.Context, operation func(Postgres) error) error {
	if p.db == nil {
		return ErrUnavailable
	}
	return audit.Transaction(ctx, p.db, func(tx orm.Query) error {
		p.tx = tx
		return operation(p)
	})
}

func (p Postgres) List(ctx context.Context, input ListQuery) (Page, error) {
	if p.db == nil {
		return Page{}, ErrUnavailable
	}
	query := p.query(ctx).Model(&User{}).Omit("password_hash", "sessions_valid_after").OrderBy("username")
	if input.Search != "" {
		query = query.Where("strpos(lower(concat_ws(' ', username, first_name, last_name, email)), lower(?)) > 0", input.Search)
	}
	if input.IsActive != nil {
		query = query.Where("is_active", *input.IsActive)
	}
	if input.RoleID != nil {
		query = query.Where("role_id", *input.RoleID)
	}
	page := Page{Items: []User{}}
	err := query.Paginate(input.Page, input.PerPage, &page.Items, &page.Total)
	return page, err
}

func (p Postgres) RequireActiveRole(ctx context.Context, roleID int64) error {
	exists, err := p.query(ctx).Table("roles").Where("id", roleID).Where("is_active", true).Exists()
	if err == nil && !exists {
		return ErrRoleUnavailable
	}
	return err
}

func (p Postgres) Update(ctx context.Context, id int64, patch Patch, cutoff *time.Time) error {
	columns := map[string]any{}
	if patch.Username != nil {
		columns["username"] = *patch.Username
	}
	if patch.SetFirstName {
		columns["first_name"] = patch.FirstName
	}
	if patch.SetLastName {
		columns["last_name"] = patch.LastName
	}
	if patch.SetEmail {
		columns["email"] = patch.Email
	}
	if patch.IsActive != nil {
		columns["is_active"] = *patch.IsActive
	}
	if cutoff != nil {
		columns["sessions_valid_after"] = *cutoff
	}
	result, err := p.query(ctx).Model(&User{}).Where("id", id).Update(columns)
	return changedUsers(result, err, 1)
}

func (p Postgres) SetActive(ctx context.Context, ids []int64, active bool, cutoff *time.Time) error {
	columns := map[string]any{"is_active": active}
	if cutoff != nil {
		columns["sessions_valid_after"] = *cutoff
	}
	result, err := p.query(ctx).Model(&User{}).Where("id IN ?", ids).Update(columns)
	return changedUsers(result, err, len(ids))
}

func (p Postgres) Delete(ctx context.Context, ids []int64) error {
	result, err := p.query(ctx).Where("id IN ?", ids).Delete(&User{})
	return changedUsers(result, err, len(ids))
}

func (p Postgres) LockAdminChanges(ctx context.Context) error {
	_, err := p.query(ctx).Exec("SELECT pg_advisory_xact_lock(hashtext('core_api.users.active_admins'))")
	return err
}

func (p Postgres) ActiveAdmins(ctx context.Context) ([]int64, error) {
	var ids []int64
	err := p.query(ctx).Model(&User{}).Where("is_super_admin", true).Where("is_active", true).Pluck("id", &ids)
	return ids, err
}

func changedUsers(result *db.Result, err error, expected int) error {
	if err != nil {
		return userWriteError(err)
	}
	if result.RowsAffected != int64(expected) {
		return ErrNotFound
	}
	return nil
}

func userWriteError(err error) error {
	var duplicate *pgconn.PgError
	if errors.As(err, &duplicate) && duplicate.ConstraintName == "users_username_unique" {
		return ErrUsernameTaken
	}
	return err
}

func foreignKey(err error) bool {
	var constraint *pgconn.PgError
	return errors.As(err, &constraint) && constraint.Code == "23503"
}
