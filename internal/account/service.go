package account

import (
	"context"
	"errors"

	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/PapilioVPN/core-api/internal/users"
	"github.com/goravel/framework/contracts/hash"
)

var (
	ErrInvalidPassword = errors.New("invalid password")
	ErrWrongPassword   = errors.New("current password is incorrect")
)

type Service struct {
	repo Postgres
	hash hash.Hash
}

func NewService(repo Postgres, hasher hash.Hash) Service {
	return Service{repo: repo, hash: hasher}
}

func (s Service) ChangePassword(ctx context.Context, user users.User, input PasswordChange) error {
	if len(input.Current) == 0 || len(input.Current) > 128 || !users.ValidPassword(input.Next) {
		return ErrInvalidPassword
	}
	if !s.hash.Check(input.Current, user.PasswordHash) {
		return ErrWrongPassword
	}
	digest, err := s.hash.Make(input.Next)
	if err != nil {
		return err
	}
	return s.repo.ChangePassword(audit.WithActor(ctx, user.ID, user.Username), user.ID, user.PasswordHash, digest, users.NextSessionCutoff())
}
