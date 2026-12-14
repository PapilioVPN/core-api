package users

import (
	"context"
	"errors"

	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/PapilioVPN/core-api/internal/auth"
	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/jackc/pgx/v5"
)

var (
	errCurrentPassword = errors.New("current password is incorrect")
	errPasswordChanged = errors.New("password changed concurrently")
)

type passwordHasher interface {
	PasswordHasher
	Check(string, string) bool
}

func (s *Service) hashPassword(password string) (string, error) {
	if len(password) < 8 || len(password) > 128 {
		return "", errPasswordLength
	}
	return s.hasher.Make(password)
}

func (s *Service) changePassword(ctx context.Context, actor identity.Actor, current, password string) (User, error) {
	if actor.UserID < 1 || actor.SessionID == "" {
		return User{}, identity.ErrUnauthenticated
	}
	digest, err := s.repo.passwordHash(ctx, actor.UserID)
	if err != nil {
		return User{}, err
	}
	if digest == nil || len(current) > 128 || !s.hasher.Check(current, *digest) {
		return User{}, errCurrentPassword
	}
	hash, err := s.hashPassword(password)
	if err != nil {
		return User{}, err
	}
	var user User
	err = pgx.BeginTxFunc(ctx, s.pool, pgx.TxOptions{IsoLevel: pgx.Serializable}, func(tx pgx.Tx) error {
		if _, err := auth.NewRepository(tx).SessionActor(ctx, actor); err != nil {
			return err
		}
		repo := NewRepository(tx)
		latest, err := repo.passwordHash(ctx, actor.UserID)
		if err != nil {
			return err
		}
		if latest == nil || *latest != *digest {
			return errPasswordChanged
		}
		user, err = repo.updatePassword(ctx, actor.UserID, hash)
		if err != nil {
			return err
		}
		if err := repo.revokeSessions(ctx, actor.UserID); err != nil {
			return err
		}
		return audit.Record(ctx, tx, actor.UserID, "user.password.update", "user", actor.UserID, struct{}{})
	})
	if err != nil {
		return User{}, err
	}
	return user, nil
}
