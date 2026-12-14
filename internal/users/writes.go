package users

import (
	"context"
	"errors"

	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/PapilioVPN/core-api/internal/auth"
	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/PapilioVPN/core-api/internal/roles"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

var (
	errUsernameInUse  = errors.New("username already exists")
	errInactiveRole   = errors.New("role is inactive")
	errLastSuperAdmin = errors.New("at least one active super admin is required")
	errEmptyPatch     = errors.New("supply at least one field to update")
)

type patchInput struct {
	FirstName *string `json:"first_name"`
	LastName  *string `json:"last_name"`
	Username  *string `json:"username"`
	Email     *string `json:"email"`
	SetEmail  bool    `json:"-"`
	IsActive  *bool   `json:"is_active"`
}

func (s *Service) create(ctx context.Context, actor identity.Actor, input CreateInput, password *string) (User, error) {
	if err := actor.RequireAccess(identity.Create); err != nil {
		return User{}, err
	}
	if password != nil {
		hash, err := s.hashPassword(*password)
		if err != nil {
			return User{}, err
		}
		input.PasswordHash = &hash
	}

	var user User
	err := pgx.BeginTxFunc(ctx, s.pool, pgx.TxOptions{IsoLevel: pgx.Serializable}, func(tx pgx.Tx) error {
		current, err := auth.NewRepository(tx).SessionActor(ctx, actor)
		if err != nil {
			return err
		}
		if err := current.RequireAccess(identity.Create); err != nil {
			return err
		}
		if err := assignableRole(ctx, roles.NewRepository(tx), current, input.RoleID); err != nil {
			return err
		}
		user, err = NewRepository(tx).Create(ctx, input)
		if err != nil {
			return err
		}
		return audit.Record(ctx, tx, current.UserID, "user.create", "user", user.ID, user)
	})
	if err != nil {
		return User{}, userWriteError(err)
	}
	return user, nil
}

func (s *Service) patch(ctx context.Context, actor identity.Actor, id int64, patch patchInput) (User, error) {
	if patch.FirstName == nil && patch.LastName == nil && patch.Username == nil && !patch.SetEmail && patch.IsActive == nil {
		return User{}, errEmptyPatch
	}
	return s.change(ctx, actor, id, identity.Update, "user.update", func(repo *Repository, _ *roles.Repository, _ identity.Actor, before User) (User, error) {
		in := UpdateInput{
			FirstName: before.FirstName, LastName: before.LastName, Username: before.Username, Email: before.Email,
			RoleID: before.RoleID, IsActive: before.IsActive, IsSuperAdmin: before.IsSuperAdmin,
		}
		if patch.FirstName != nil {
			in.FirstName = *patch.FirstName
		}
		if patch.LastName != nil {
			in.LastName = *patch.LastName
		}
		if patch.Username != nil {
			in.Username = *patch.Username
		}
		if patch.SetEmail {
			in.Email = patch.Email
		}
		if patch.IsActive != nil {
			in.IsActive = *patch.IsActive
		}
		if before.IsActive && !in.IsActive {
			if err := canDeactivate(ctx, repo, before); err != nil {
				return User{}, err
			}
			if err := repo.revokeSessions(ctx, id); err != nil {
				return User{}, err
			}
		}
		return repo.Update(ctx, id, in)
	})
}

func (s *Service) delete(ctx context.Context, actor identity.Actor, id int64) (User, error) {
	return s.change(ctx, actor, id, identity.Delete, "user.delete", func(repo *Repository, _ *roles.Repository, _ identity.Actor, before User) (User, error) {
		if err := canDeactivate(ctx, repo, before); err != nil {
			return User{}, err
		}
		return repo.Delete(ctx, id)
	})
}

func (s *Service) setRole(ctx context.Context, actor identity.Actor, id, roleID int64) (User, error) {
	return s.change(ctx, actor, id, identity.Update, "user.role.update", func(repo *Repository, roleRepo *roles.Repository, current identity.Actor, _ User) (User, error) {
		if err := assignableRole(ctx, roleRepo, current, roleID); err != nil {
			return User{}, err
		}
		return repo.assignRole(ctx, id, roleID)
	})
}

func (s *Service) change(ctx context.Context, actor identity.Actor, id int64, permission identity.Permission, action string,
	write func(*Repository, *roles.Repository, identity.Actor, User) (User, error),
) (User, error) {
	var user User
	err := pgx.BeginTxFunc(ctx, s.pool, pgx.TxOptions{IsoLevel: pgx.Serializable}, func(tx pgx.Tx) error {
		current, err := auth.NewRepository(tx).SessionActor(ctx, actor)
		if err != nil {
			return err
		}
		if err := current.RequireAccess(permission); err != nil {
			return err
		}
		repo, roleRepo := NewRepository(tx), roles.NewRepository(tx)
		before, err := repo.Get(ctx, id)
		if err != nil {
			return err
		}
		if before.IsSuperAdmin && !current.SuperAdmin {
			return identity.ErrForbidden
		}
		if err := roles.RequireDelegable(ctx, roleRepo, current, before.RoleID); err != nil {
			return err
		}
		user, err = write(repo, roleRepo, current, before)
		if err != nil {
			return err
		}
		return audit.Record(ctx, tx, current.UserID, action, "user", id, user)
	})
	if err != nil {
		return User{}, userWriteError(err)
	}
	return user, nil
}

func assignableRole(ctx context.Context, repo *roles.Repository, actor identity.Actor, id int64) error {
	role, err := repo.Get(ctx, id)
	if err != nil {
		return err
	}
	if role.Key == roles.SuperAdminKey && !actor.SuperAdmin {
		return identity.ErrForbidden
	}
	if !role.IsActive {
		return errInactiveRole
	}
	return roles.RequireDelegable(ctx, repo, actor, id)
}

func canDeactivate(ctx context.Context, repo *Repository, before User) error {
	if !before.IsActive || !before.IsSuperAdmin {
		return nil
	}
	active, err := repo.activeSuperAdmins(ctx)
	if err != nil {
		return err
	}
	if active < 2 {
		return errLastSuperAdmin
	}
	return nil
}

func userWriteError(err error) error {
	var databaseError *pgconn.PgError
	if errors.As(err, &databaseError) && databaseError.ConstraintName == "tbl_users_username_key" {
		return errUsernameInUse
	}
	return err
}
