package scopes

import (
	"context"
	_ "embed"

	"github.com/PapilioVPN/core-api/internal/paging"
	"github.com/jackc/pgx/v5"
)

var (
	//go:embed sql/search.sql
	searchSQL string
	//go:embed sql/count.sql
	countSQL string
	//go:embed sql/active_counts.sql
	activeCountsSQL string
	//go:embed sql/by_ids.sql
	byIDsSQL string
	//go:embed sql/by_key.sql
	byKeySQL string
)

type ActiveCount struct {
	IsActive bool
	Count    int64
}

func (r *Repository) Search(ctx context.Context, filter Filter, page paging.Request) ([]Scope, error) {
	rows, err := r.db.Query(ctx, searchSQL, filter.Title, filter.IsActive, page.Size, page.Offset())
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[Scope])
}

func (r *Repository) Count(ctx context.Context, filter Filter) (int64, error) {
	var total int64
	err := r.db.QueryRow(ctx, countSQL, filter.Title, filter.IsActive).Scan(&total)
	return total, err
}

func (r *Repository) ActiveCounts(ctx context.Context) ([]ActiveCount, error) {
	rows, err := r.db.Query(ctx, activeCountsSQL)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[ActiveCount])
}

func (r *Repository) ByIDs(ctx context.Context, ids []int64) ([]Scope, error) {
	if len(ids) == 0 {
		return []Scope{}, nil
	}
	rows, err := r.db.Query(ctx, byIDsSQL, ids)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[Scope])
}

func (r *Repository) ByKey(ctx context.Context, key string) (Scope, error) {
	return scanScope(r.db.QueryRow(ctx, byKeySQL, key))
}
