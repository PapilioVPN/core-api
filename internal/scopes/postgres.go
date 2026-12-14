package scopes

import (
	"context"
	"errors"

	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/goravel/framework/contracts/database/db"
	"github.com/goravel/framework/contracts/database/orm"
	goravelerrors "github.com/goravel/framework/errors"
	"github.com/jackc/pgx/v5/pgconn"
)

var (
	ErrUnavailable = errors.New("scope database is unavailable")
	ErrNotFound    = errors.New("scope not found")
	ErrKeyTaken    = errors.New("scope key already exists")
	ErrInUse       = errors.New("scope is assigned to a role")
)

type Postgres struct {
	db orm.Orm
}

func NewPostgres(db orm.Orm) Postgres {
	return Postgres{db: db}
}

func (p Postgres) List(ctx context.Context, input ListQuery) (Page, error) {
	if p.db == nil {
		return Page{}, ErrUnavailable
	}
	query := p.db.WithContext(ctx).Query().Model(&Scope{}).OrderBy("key")
	if input.Search != "" {
		query = query.Where(
			"(strpos(lower(key), lower(?)) > 0 OR strpos(lower(title), lower(?)) > 0)",
			input.Search, input.Search,
		)
	}
	if input.IsActive != nil {
		query = query.Where("is_active", *input.IsActive)
	}
	result := Page{Items: []Scope{}}
	err := query.Paginate(input.Page, input.PerPage, &result.Items, &result.Total)
	return result, err
}

func (p Postgres) Find(ctx context.Context, id int64) (Scope, error) {
	var scope Scope
	if p.db == nil {
		return scope, ErrUnavailable
	}
	err := p.db.WithContext(ctx).Query().Where("id", id).FirstOrFail(&scope)
	if errors.Is(err, goravelerrors.OrmRecordNotFound) {
		return scope, ErrNotFound
	}
	return scope, err
}

func (p Postgres) Create(ctx context.Context, scope *Scope) error {
	if p.db == nil {
		return ErrUnavailable
	}
	err := audit.Transaction(ctx, p.db, func(tx orm.Query) error {
		return tx.Create(scope)
	})
	var conflict *pgconn.PgError
	if errors.As(err, &conflict) && conflict.ConstraintName == "scopes_key_unique" {
		return ErrKeyTaken
	}
	return err
}

func (p Postgres) Update(ctx context.Context, id int64, patch Patch) error {
	if p.db == nil {
		return ErrUnavailable
	}
	columns := map[string]any{}
	if patch.Title != nil {
		columns["title"] = *patch.Title
	}
	if patch.SetDescription {
		columns["description"] = patch.Description
	}
	if patch.IsActive != nil {
		columns["is_active"] = *patch.IsActive
	}
	return audit.Transaction(ctx, p.db, func(tx orm.Query) error {
		result, err := tx.Model(&Scope{}).Where("id", id).Update(columns)
		return checkWrite(result, err)
	})
}

func (p Postgres) Delete(ctx context.Context, id int64) error {
	if p.db == nil {
		return ErrUnavailable
	}
	return audit.Transaction(ctx, p.db, func(tx orm.Query) error {
		result, err := tx.Where("id", id).Delete(&Scope{})
		var constraint *pgconn.PgError
		if errors.As(err, &constraint) && constraint.Code == "23503" {
			return ErrInUse
		}
		return checkWrite(result, err)
	})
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
