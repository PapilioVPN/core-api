package roles

import (
	"errors"
	"time"

	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/PapilioVPN/core-api/internal/paging"
	"github.com/PapilioVPN/core-api/internal/scopes"
)

var (
	ErrScopeNotFound      = errors.New("scope not found")
	ErrAssignmentNotFound = errors.New("scope assignment not found")
	ErrAlreadyAssigned    = errors.New("scope is already assigned")
	ErrDuplicateScope     = errors.New("scope is repeated in the batch")
	ErrDelegationDenied   = errors.New("scope permissions cannot be delegated by this actor")
	ErrInvalidAssignment  = errors.New("invalid scope assignment")
	ErrAssignmentBatch    = errors.New("scope assignment batch must contain 1 to 100 items")
)

type Assignment struct {
	ID          int64     `json:"id"`
	RoleID      int64     `json:"role_id"`
	ScopeID     int64     `json:"scope_id"`
	Permissions int16     `json:"permissions"`
	CreatedAt   time.Time `json:"created_at"`
	UpdatedAt   time.Time `json:"updated_at"`
}

type AssignmentInput struct {
	ScopeID     int64
	Permissions int16
}

type AssignmentPage struct {
	Items   []Assignment
	Pager   paging.Metadata
	Scopes  []scopes.Scope
	Options []scopes.Scope
}

type AssignmentIssue struct {
	Index int
	Err   error
}

type AssignmentBatch struct {
	Items  []Assignment
	Issues []AssignmentIssue
}

type grantActor struct {
	roleID     int64
	active     bool
	superAdmin bool
	expiresAt  time.Time
	revokedAt  *time.Time
}

type grantScope struct {
	id      int64
	key     string
	active  bool
	held    int16
	current *int16
}

func (s grantScope) allowsChange(superAdmin bool, proposed int16) bool {
	if superAdmin {
		return true
	}
	if s.current != nil {
		proposed |= *s.current
	}
	return proposed == 0 || s.active && s.held&proposed == proposed
}

func validAssignment(item AssignmentInput) bool {
	return item.ScopeID > 0 && item.Permissions >= 0 && identity.Permission(item.Permissions)&^identity.All == 0
}
