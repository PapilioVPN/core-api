package users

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
	//go:embed sql/role_counts.sql
	roleCountsSQL string
)

type ActiveCount struct {
	IsActive bool
	Count    int64
}

type RoleCount struct {
	RoleID int64
	Count  int64
}

func (r *Repository) Search(ctx context.Context, filter Filter, page paging.Request) ([]User, error) {
	rows, err := r.db.Query(ctx, searchSQL, filter.Query, filter.RoleID, filter.IsActive, page.Size, page.Offset())
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[User])
}

func (r *Repository) Count(ctx context.Context, filter Filter) (int64, error) {
	var total int64
	err := r.db.QueryRow(ctx, countSQL, filter.Query, filter.RoleID, filter.IsActive).Scan(&total)
	return total, err
}

func (r *Repository) ActiveCounts(ctx context.Context) ([]ActiveCount, error) {
	rows, err := r.db.Query(ctx, activeCountsSQL)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[ActiveCount])
}

func (r *Repository) RoleCounts(ctx context.Context, selected *int64, limit int) ([]RoleCount, error) {
	rows, err := r.db.Query(ctx, roleCountsSQL, selected, limit)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[RoleCount])
}
