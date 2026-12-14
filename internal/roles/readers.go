package roles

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
	//go:embed sql/scope_permissions.sql
	scopePermissionsSQL string
)

type ActiveCount struct {
	IsActive bool
	Count    int64
}

func (r *Repository) Search(ctx context.Context, filter Filter, page paging.Request) ([]Role, error) {
	rows, err := r.db.Query(ctx, searchSQL, filter.Title, filter.IsActive, page.Size, page.Offset())
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[Role])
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

func (r *Repository) ByIDs(ctx context.Context, ids []int64) ([]Role, error) {
	if len(ids) == 0 {
		return []Role{}, nil
	}
	rows, err := r.db.Query(ctx, byIDsSQL, ids)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[Role])
}

func (r *Repository) ScopePermissions(ctx context.Context, roleIDs []int64) (map[int64][]ScopePermission, error) {
	permissions := make(map[int64][]ScopePermission, len(roleIDs))
	if len(roleIDs) == 0 {
		return permissions, nil
	}

	rows, err := r.db.Query(ctx, scopePermissionsSQL, roleIDs)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	for rows.Next() {
		var roleID int64
		var scope ScopePermission
		if err := rows.Scan(&roleID, &scope.ScopeID, &scope.Key, &scope.Title,
			&scope.IsActive, &scope.Permissions); err != nil {
			return nil, err
		}
		permissions[roleID] = append(permissions[roleID], scope)
	}
	return permissions, rows.Err()
}
