package roles

import (
	"context"
	"errors"

	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/PapilioVPN/core-api/internal/auth"
	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

var (
	errRolePatch   = errors.New("role patch contains no fields")
	errRoleInUse   = errors.New("role is assigned to an operator")
	errRoleExists  = errors.New("role key already exists")
	errPrimaryRole = errors.New("the super-admin role is protected")
)

const SuperAdminKey = "super-admin"

type patchInput struct {
	Title          *string
	Description    *string
	SetDescription bool
	IsActive       *bool
}

// RequireDelegable checks every stored grant including inactive scopes that can be enabled later.
func RequireDelegable(ctx context.Context, repo *Repository, actor identity.Actor, id int64) error {
	if actor.SuperAdmin {
		return nil
	}
	grants, err := repo.ScopePermissions(ctx, []int64{id})
	if err != nil {
		return err
	}
	for _, grant := range grants[id] {
		if !actor.CanDelegate(grant.Key, int(grant.Permissions)) {
			return identity.ErrForbidden
		}
	}
	return nil
}

func (s *Service) Create(ctx context.Context, actor identity.Actor, in CreateInput) (Role, error) {
	if in.Key == SuperAdminKey {
		return Role{}, errPrimaryRole
	}
	var role Role
	err := pgx.BeginTxFunc(ctx, s.pool, pgx.TxOptions{IsoLevel: pgx.Serializable}, func(tx pgx.Tx) error {
		current, err := auth.NewRepository(tx).SessionActor(ctx, actor)
		if err != nil {
			return err
		}
		if err := current.RequireAccess(identity.Create); err != nil {
			return err
		}
		role, err = NewRepository(tx).Create(ctx, in)
		if err != nil {
			return roleError(err)
		}
		return audit.Record(ctx, tx, current.UserID, "role.create", "role", role.ID, role)
	})
	if err != nil {
		return Role{}, err
	}
	return role, nil
}

func (s *Service) Patch(ctx context.Context, actor identity.Actor, id int64, patch patchInput) (Role, error) {
	if patch.Title == nil && !patch.SetDescription && patch.IsActive == nil {
		return Role{}, errRolePatch
	}
	return s.change(ctx, actor, id, identity.Update, patch)
}

func (s *Service) Delete(ctx context.Context, actor identity.Actor, id int64) (Role, error) {
	return s.change(ctx, actor, id, identity.Delete, patchInput{})
}

func (s *Service) change(ctx context.Context, actor identity.Actor, id int64, permission identity.Permission, patch patchInput) (Role, error) {
	var result Role
	err := pgx.BeginTxFunc(ctx, s.pool, pgx.TxOptions{IsoLevel: pgx.Serializable}, func(tx pgx.Tx) error {
		current, err := auth.NewRepository(tx).SessionActor(ctx, actor)
		if err != nil {
			return err
		}
		if err := current.RequireAccess(permission); err != nil {
			return err
		}
		repo := NewRepository(tx)
		before, err := repo.Get(ctx, id)
		if err != nil {
			return err
		}
		if before.Key == SuperAdminKey &&
			(!current.SuperAdmin || permission == identity.Delete || patch.IsActive != nil && !*patch.IsActive) {
			return errPrimaryRole
		}
		if err := RequireDelegable(ctx, repo, current, id); err != nil {
			return err
		}

		action := "role.update"
		if permission == identity.Delete {
			action = "role.delete"
			result, err = repo.Delete(ctx, id)
		} else {
			in := UpdateInput{Title: before.Title, Description: before.Description, IsActive: before.IsActive}
			if patch.Title != nil {
				in.Title = *patch.Title
			}
			if patch.SetDescription {
				in.Description = patch.Description
			}
			if patch.IsActive != nil {
				in.IsActive = *patch.IsActive
			}
			result, err = repo.Update(ctx, id, in)
		}
		if err != nil {
			return roleError(err)
		}
		return audit.Record(ctx, tx, current.UserID, action, "role", id, result)
	})
	if err != nil {
		return Role{}, err
	}
	return result, nil
}

func roleError(err error) error {
	var databaseError *pgconn.PgError
	if errors.As(err, &databaseError) {
		switch databaseError.ConstraintName {
		case "tbl_roles_key_key":
			return errRoleExists
		case "tbl_users_role_id_fkey":
			return errRoleInUse
		}
	}
	return err
}
