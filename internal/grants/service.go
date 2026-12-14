package grants

import (
	"context"
	"errors"
	"slices"
)

var (
	ErrPermissions = errors.New("choose one or more distinct permissions")
	ErrInvalidID   = errors.New("invalid role or scope ID")
)

type Service struct {
	repo Postgres
}

func NewService(repo Postgres) Service {
	return Service{repo: repo}
}

func (s Service) ListForRole(ctx context.Context, roleID int64) ([]Grant, error) {
	rows, err := s.repo.ListForRole(ctx, roleID)
	if err != nil {
		return nil, err
	}
	result := make([]Grant, 0, len(rows))
	for _, row := range rows {
		grant := Grant{ScopeID: row.ScopeID, Key: row.Key, Title: row.Title, IsActive: row.IsActive}
		for index, name := range permissionNames {
			if row.Mask&(1<<index) != 0 {
				grant.Permissions = append(grant.Permissions, name)
			}
		}
		result = append(result, grant)
	}
	return result, nil
}

func (s Service) Attach(ctx context.Context, roleID, scopeID int64, permissions []string) error {
	if roleID < 1 || scopeID < 1 {
		return ErrInvalidID
	}
	mask, err := permissionMask(permissions)
	if err != nil {
		return err
	}
	return s.repo.Attach(ctx, roleID, scopeID, mask)
}

func (s Service) Update(ctx context.Context, roleID, scopeID int64, permissions []string) error {
	if roleID < 1 || scopeID < 1 {
		return ErrInvalidID
	}
	mask, err := permissionMask(permissions)
	if err != nil {
		return err
	}
	return s.repo.Update(ctx, roleID, scopeID, mask)
}

func (s Service) Detach(ctx context.Context, roleID, scopeID int64) error {
	if roleID < 1 || scopeID < 1 {
		return ErrInvalidID
	}
	return s.repo.Detach(ctx, roleID, scopeID)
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
