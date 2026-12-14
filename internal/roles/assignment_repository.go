package roles

import (
	"context"
	_ "embed"
	"errors"

	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/PapilioVPN/core-api/internal/paging"
	"github.com/PapilioVPN/core-api/internal/scopes"
	"github.com/jackc/pgx/v5"
)

var (
	//go:embed sql/lock_grant_actor.sql
	lockGrantActorSQL string
	//go:embed sql/lock_grant_roles.sql
	lockGrantRolesSQL string
	//go:embed sql/grant_scopes.sql
	grantScopesSQL string
	//go:embed sql/create_assignment.sql
	createAssignmentSQL string
	//go:embed sql/update_assignment.sql
	updateAssignmentSQL string
	//go:embed sql/delete_assignment.sql
	deleteAssignmentSQL string
	//go:embed sql/create_assignments.sql
	createAssignmentsSQL string
	//go:embed sql/update_assignments.sql
	updateAssignmentsSQL string
	//go:embed sql/list_assignments.sql
	listAssignmentsSQL string
	//go:embed sql/count_assignments.sql
	countAssignmentsSQL string
	//go:embed sql/assignment_scope_options.sql
	assignmentScopeOptionsSQL string
	//go:embed sql/assignment_scopes_by_ids.sql
	assignmentScopesByIDsSQL string
)

func (r *Repository) lockGrantActor(ctx context.Context, actor identity.Actor) (grantActor, error) {
	var current grantActor
	err := r.db.QueryRow(ctx, lockGrantActorSQL, actor.SessionID, actor.UserID).Scan(
		&current.roleID, &current.active, &current.superAdmin, &current.expiresAt, &current.revokedAt,
	)
	if errors.Is(err, pgx.ErrNoRows) {
		return grantActor{}, identity.ErrUnauthenticated
	}
	return current, err
}

type grantRole struct {
	key    string
	active bool
}

func (r *Repository) lockGrantRoles(ctx context.Context, actorRole, targetRole int64) (map[int64]grantRole, error) {
	rows, err := r.db.Query(ctx, lockGrantRolesSQL, []int64{actorRole, targetRole})
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	roles := make(map[int64]grantRole, 2)
	for rows.Next() {
		var id int64
		var role grantRole
		if err := rows.Scan(&id, &role.key, &role.active); err != nil {
			return nil, err
		}
		roles[id] = role
	}
	return roles, rows.Err()
}

func (r *Repository) grantScopes(ctx context.Context, actorRole, targetRole int64, ids []int64) (map[int64]grantScope, int16, error) {
	rows, err := r.db.Query(ctx, grantScopesSQL, actorRole, targetRole, ids)
	if err != nil {
		return nil, 0, err
	}
	defer rows.Close()

	scopes := make(map[int64]grantScope, len(ids))
	var accessMask int16
	for rows.Next() {
		var scope grantScope
		if err := rows.Scan(&scope.id, &scope.key, &scope.active, &scope.held, &scope.current); err != nil {
			return nil, 0, err
		}
		if scope.key == "access" && scope.active {
			accessMask = scope.held
		}
		scopes[scope.id] = scope
	}
	return scopes, accessMask, rows.Err()
}

func (r *Repository) writeAssignment(ctx context.Context, roleID int64, op identity.Permission, item AssignmentInput) (Assignment, error) {
	var row pgx.Row
	switch op {
	case identity.Create:
		row = r.db.QueryRow(ctx, createAssignmentSQL, roleID, item.ScopeID, item.Permissions)
	case identity.Update:
		row = r.db.QueryRow(ctx, updateAssignmentSQL, roleID, item.ScopeID, item.Permissions)
	case identity.Delete:
		row = r.db.QueryRow(ctx, deleteAssignmentSQL, roleID, item.ScopeID)
	default:
		return Assignment{}, ErrInvalidAssignment
	}
	var result Assignment
	err := row.Scan(&result.ID, &result.RoleID, &result.ScopeID, &result.Permissions, &result.CreatedAt, &result.UpdatedAt)
	return result, err
}

func (r *Repository) writeAssignments(ctx context.Context, roleID int64, op identity.Permission, items []AssignmentInput) ([]Assignment, error) {
	var query string
	switch op {
	case identity.Create:
		query = createAssignmentsSQL
	case identity.Update:
		query = updateAssignmentsSQL
	default:
		return nil, ErrInvalidAssignment
	}
	ids := make([]int64, 0, len(items))
	masks := make([]int16, 0, len(items))
	for _, item := range items {
		ids = append(ids, item.ScopeID)
		masks = append(masks, item.Permissions)
	}

	rows, err := r.db.Query(ctx, query, roleID, ids, masks)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[Assignment])
}

func (r *Repository) listAssignments(ctx context.Context, roleID int64, scopeID *int64, page paging.Request) ([]Assignment, error) {
	rows, err := r.db.Query(ctx, listAssignmentsSQL, roleID, scopeID, page.Size, page.Offset())
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[Assignment])
}

func (r *Repository) countAssignments(ctx context.Context, roleID int64, scopeID *int64) (int64, error) {
	var count int64
	err := r.db.QueryRow(ctx, countAssignmentsSQL, roleID, scopeID).Scan(&count)
	return count, err
}

func (r *Repository) assignmentOptions(ctx context.Context, roleID int64, selected *int64, limit int) ([]scopes.Scope, error) {
	rows, err := r.db.Query(ctx, assignmentScopeOptionsSQL, roleID, selected, limit)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[scopes.Scope])
}

func (r *Repository) assignmentScopes(ctx context.Context, ids []int64) ([]scopes.Scope, error) {
	if len(ids) == 0 {
		return []scopes.Scope{}, nil
	}
	rows, err := r.db.Query(ctx, assignmentScopesByIDsSQL, ids)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[scopes.Scope])
}
