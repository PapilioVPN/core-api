package roles

import (
	"context"
	"errors"
	"math"
	"regexp"
	"slices"
	"strings"
	"unicode/utf8"
)

var (
	ErrInvalidPage  = errors.New("invalid role page")
	ErrInvalidKey   = errors.New("invalid role key")
	ErrInvalidTitle = errors.New("invalid role title")
	ErrEmptyPatch   = errors.New("at least one role field is required")
	ErrPermissions  = errors.New("choose one or more distinct permissions")
)

var roleKey = regexp.MustCompile(`^[a-z][a-z0-9-]{0,54}$`)

type Service struct {
	repo Postgres
}

func NewService(repo Postgres) Service {
	return Service{repo: repo}
}

func (s Service) List(ctx context.Context, query ListQuery) (Page, error) {
	if query.Page < 1 || query.PerPage < 1 || query.PerPage > 100 || query.Page-1 > math.MaxInt/query.PerPage {
		return Page{}, ErrInvalidPage
	}
	query.Search = strings.TrimSpace(query.Search)
	return s.repo.List(ctx, query)
}

func (s Service) Get(ctx context.Context, id int64) (Detail, error) {
	role, err := s.repo.Find(ctx, id)
	if err != nil {
		return Detail{}, err
	}
	grants, err := s.repo.Grants(ctx, id)
	if err != nil {
		return Detail{}, err
	}
	result := Detail{Role: role, Scopes: make([]Grant, 0, len(grants))}
	for _, row := range grants {
		grant := Grant{ScopeID: row.ScopeID, Key: row.Key, Title: row.Title, IsActive: row.IsActive}
		for index, name := range permissionNames {
			if row.Mask&(1<<index) != 0 {
				grant.Permissions = append(grant.Permissions, name)
			}
		}
		result.Scopes = append(result.Scopes, grant)
	}
	return result, nil
}

func (s Service) Create(ctx context.Context, input CreateInput) (Role, error) {
	if !roleKey.MatchString(input.Key) {
		return Role{}, ErrInvalidKey
	}
	title, err := roleTitle(input.Title)
	if err != nil {
		return Role{}, err
	}
	role := Role{Key: input.Key, Title: title, Description: input.Description, IsActive: true}
	if input.IsActive != nil {
		role.IsActive = *input.IsActive
	}
	if err := s.repo.Create(ctx, &role); err != nil {
		return Role{}, err
	}
	return role, nil
}

func (s Service) Update(ctx context.Context, id int64, patch Patch) error {
	if patch.Title == nil && !patch.SetDescription && patch.IsActive == nil {
		return ErrEmptyPatch
	}
	if patch.Title != nil {
		title, err := roleTitle(*patch.Title)
		if err != nil {
			return err
		}
		patch.Title = &title
	}
	return s.repo.Update(ctx, id, patch)
}

func (s Service) Delete(ctx context.Context, id int64) error {
	return s.repo.Delete(ctx, id)
}

func (s Service) AttachScope(ctx context.Context, roleID, scopeID int64, permissions []string) error {
	mask, err := permissionMask(permissions)
	if err != nil {
		return err
	}
	return s.repo.AttachScope(ctx, roleID, scopeID, mask)
}

func (s Service) UpdateScope(ctx context.Context, roleID, scopeID int64, permissions []string) error {
	mask, err := permissionMask(permissions)
	if err != nil {
		return err
	}
	return s.repo.UpdateScope(ctx, roleID, scopeID, mask)
}

func (s Service) DetachScope(ctx context.Context, roleID, scopeID int64) error {
	return s.repo.DetachScope(ctx, roleID, scopeID)
}

func (s Service) Allows(ctx context.Context, roleID int64, scope string, permission Permission) (bool, error) {
	if roleID <= 0 || permission == 0 || permission & ^(Read|Create|Update|Delete) != 0 {
		return false, nil
	}
	return s.repo.Allows(ctx, roleID, scope, permission)
}

func permissionMask(permissions []string) (Permission, error) {
	var mask Permission
	for _, name := range permissions {
		index := slices.Index(permissionNames[:], name)
		if index == -1 || mask&(1<<index) != 0 {
			return 0, ErrPermissions
		}
		mask |= 1 << index
	}
	if mask == 0 {
		return 0, ErrPermissions
	}
	return mask, nil
}

func roleTitle(value string) (string, error) {
	title := strings.TrimSpace(value)
	if title == "" || utf8.RuneCountInString(title) > 55 {
		return "", ErrInvalidTitle
	}
	return title, nil
}
