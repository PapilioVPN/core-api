package roles

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"time"

	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/PapilioVPN/core-api/internal/paging"
	"github.com/jackc/pgx/v5"
)

const maxAssignmentsPerBatch = 100

func (s *Service) ListAssignments(ctx context.Context, actor identity.Actor, roleID int64, scopeID *int64, page paging.Request) (AssignmentPage, error) {
	if err := actor.RequireAccess(identity.Read); err != nil {
		return AssignmentPage{}, err
	}
	if err := page.Validate(); err != nil {
		return AssignmentPage{}, err
	}
	if _, err := s.repo.Get(ctx, roleID); err != nil {
		return AssignmentPage{}, err
	}
	items, err := s.repo.listAssignments(ctx, roleID, scopeID, page)
	if err != nil {
		return AssignmentPage{}, err
	}
	count, err := s.repo.countAssignments(ctx, roleID, scopeID)
	if err != nil {
		return AssignmentPage{}, err
	}

	limit := 5
	if scopeID != nil {
		limit++
	}
	options, err := s.repo.assignmentOptions(ctx, roleID, scopeID, limit)
	if err != nil {
		return AssignmentPage{}, err
	}
	if len(options) > 5 && (scopeID == nil || options[0].ID != *scopeID) {
		options = options[:5]
	}
	ids := make([]int64, 0, len(items)+len(options))
	for _, item := range items {
		ids = append(ids, item.ScopeID)
	}
	for _, option := range options {
		ids = append(ids, option.ID)
	}
	related, err := s.repo.assignmentScopes(ctx, ids)
	if err != nil {
		return AssignmentPage{}, err
	}
	return AssignmentPage{Items: items, Pager: page.Metadata(count), Scopes: related, Options: options}, nil
}

func (s *Service) ChangeAssignment(ctx context.Context, actor identity.Actor, roleID int64, op identity.Permission, item AssignmentInput) (Assignment, error) {
	result, err := s.changeAssignments(ctx, actor, roleID, op, []AssignmentInput{item}, true)
	if err != nil {
		return Assignment{}, err
	}
	if len(result.Issues) > 0 {
		return Assignment{}, result.Issues[0].Err
	}
	return result.Items[0], nil
}

func (s *Service) ChangeAssignments(ctx context.Context, actor identity.Actor, roleID int64, op identity.Permission, items []AssignmentInput) (AssignmentBatch, error) {
	return s.changeAssignments(ctx, actor, roleID, op, items, false)
}

func (s *Service) changeAssignments(ctx context.Context, actor identity.Actor, roleID int64, op identity.Permission, items []AssignmentInput, single bool) (AssignmentBatch, error) {
	if actor.UserID < 1 || actor.SessionID == "" {
		return AssignmentBatch{}, identity.ErrUnauthenticated
	}
	if op != identity.Create && op != identity.Update && (op != identity.Delete || !single) {
		return AssignmentBatch{}, ErrInvalidAssignment
	}
	if len(items) == 0 || len(items) > maxAssignmentsPerBatch {
		return AssignmentBatch{}, ErrAssignmentBatch
	}
	ids := make([]int64, 0, len(items))
	for _, item := range items {
		if !validAssignment(item) {
			return AssignmentBatch{}, ErrInvalidAssignment
		}
		ids = append(ids, item.ScopeID)
	}

	result := AssignmentBatch{Items: []Assignment{}}
	err := pgx.BeginTxFunc(ctx, s.pool, pgx.TxOptions{IsoLevel: pgx.Serializable}, func(tx pgx.Tx) error {
		repo := NewRepository(tx)
		current, err := repo.lockGrantActor(ctx, actor)
		if err != nil {
			return err
		}
		actorRole := current.roleID
		if current.superAdmin {
			actorRole = roleID
		}
		roles, err := repo.lockGrantRoles(ctx, actorRole, roleID)
		if err != nil {
			return err
		}

		scopeStates, accessMask, err := repo.grantScopes(ctx, current.roleID, roleID, ids)
		if err != nil {
			return err
		}
		if !current.active || !current.superAdmin && !roles[current.roleID].active ||
			current.revokedAt != nil || !current.expiresAt.After(time.Now()) {
			return identity.ErrUnauthenticated
		}
		if !current.superAdmin && identity.Permission(accessMask)&op != op {
			return identity.ErrForbidden
		}
		target, ok := roles[roleID]
		if !ok {
			return ErrNotFound
		}
		if target.key == SuperAdminKey && !current.superAdmin {
			return identity.ErrForbidden
		}

		accepted, issues := selectAssignments(op, items, scopeStates, current.superAdmin)
		result.Issues = issues
		if len(accepted) == 0 {
			return nil
		}
		if single {
			row, err := repo.writeAssignment(ctx, roleID, op, accepted[0])
			if err != nil {
				return err
			}
			result.Items = []Assignment{row}
		} else {
			written, err := repo.writeAssignments(ctx, roleID, op, accepted)
			if err != nil {
				return err
			}
			result.Items, err = orderAssignments(accepted, written)
			if err != nil {
				return err
			}
		}
		return auditAssignments(ctx, tx, actor.UserID, op, result.Items, scopeStates)
	})
	if err != nil {
		return AssignmentBatch{}, err
	}
	return result, nil
}

func selectAssignments(op identity.Permission, items []AssignmentInput, states map[int64]grantScope, superAdmin bool) ([]AssignmentInput, []AssignmentIssue) {
	accepted := make([]AssignmentInput, 0, len(items))
	var issues []AssignmentIssue
	seen := make(map[int64]bool, len(items))
	for index, item := range items {
		scope, exists := states[item.ScopeID]
		var rejection error
		switch {
		case seen[item.ScopeID]:
			rejection = ErrDuplicateScope
		case !exists:
			rejection = ErrScopeNotFound
		case op == identity.Create && scope.current != nil:
			rejection = ErrAlreadyAssigned
		case op != identity.Create && scope.current == nil:
			rejection = ErrAssignmentNotFound
		case !scope.allowsChange(superAdmin, item.Permissions):
			rejection = ErrDelegationDenied
		default:
			accepted = append(accepted, item)
		}
		seen[item.ScopeID] = true
		if rejection != nil {
			issues = append(issues, AssignmentIssue{Index: index, Err: rejection})
		}
	}
	return accepted, issues
}

func orderAssignments(accepted []AssignmentInput, written []Assignment) ([]Assignment, error) {
	if len(accepted) != len(written) {
		return nil, errors.New("role scope write returned an unexpected number of assignments")
	}
	byID := make(map[int64]Assignment, len(written))
	for _, item := range written {
		byID[item.ScopeID] = item
	}
	ordered := make([]Assignment, 0, len(accepted))
	for _, item := range accepted {
		row, ok := byID[item.ScopeID]
		if !ok {
			return nil, fmt.Errorf("role scope write did not return scope %d", item.ScopeID)
		}
		ordered = append(ordered, row)
	}
	return ordered, nil
}

func auditAssignments(ctx context.Context, tx pgx.Tx, actorID int64, op identity.Permission, assignments []Assignment, states map[int64]grantScope) error {
	action := "role_scope.create"
	switch op {
	case identity.Update:
		action = "role_scope.update"
	case identity.Delete:
		action = "role_scope.delete"
	}
	entries := make([]audit.Entry, 0, len(assignments))
	for _, assignment := range assignments {
		after := &assignment.Permissions
		if op == identity.Delete {
			after = nil
		}
		details, err := json.Marshal(struct {
			RoleID  int64  `json:"role_id"`
			ScopeID int64  `json:"scope_id"`
			Before  *int16 `json:"previous_permissions"`
			After   *int16 `json:"permissions"`
		}{assignment.RoleID, assignment.ScopeID, states[assignment.ScopeID].current, after})
		if err != nil {
			return err
		}
		entries = append(entries, audit.Entry{ResourceID: assignment.ID, Details: details})
	}
	return audit.Append(ctx, tx, actorID, action, "role_scope", entries)
}
