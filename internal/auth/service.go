package auth

import (
	"context"
	"errors"

	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/PapilioVPN/core-api/internal/users"
	"github.com/goravel/framework/contracts/hash"
	goravelerrors "github.com/goravel/framework/errors"
)

var ErrInvalidCredentials = errors.New("invalid username or password")

// Keep the cost of unsuccessful lookups comparable to password verification.
const dummyHash = "$argon2id$v=19$m=32768,t=2,p=1$AAAAAAAAAAAAAAAAAAAAAA$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"

type Service struct {
	users users.Service
	hash  hash.Hash
	audit audit.Service
}

func NewService(accounts users.Service, hasher hash.Hash, trail audit.Service) Service {
	return Service{users: accounts, hash: hasher, audit: trail}
}

func (s Service) VerifyCredentials(ctx context.Context, credentials Credentials) (users.User, error) {
	user, err := s.users.FindByUsername(ctx, credentials.Username)
	if err != nil && !errors.Is(err, goravelerrors.OrmRecordNotFound) {
		return users.User{}, err
	}

	digest := dummyHash
	if err == nil && user.IsActive {
		digest = user.PasswordHash
	}
	if !s.hash.Check(credentials.Password, digest) || user.ID == 0 || !user.IsActive {
		return users.User{}, ErrInvalidCredentials
	}
	return user, nil
}

func (s Service) checkSignIn(ctx context.Context, user users.User) error {
	current, err := s.users.Get(ctx, user.ID)
	if errors.Is(err, users.ErrNotFound) || err == nil && (!current.IsActive || current.PasswordHash != user.PasswordHash) {
		return ErrInvalidCredentials
	}
	if err != nil {
		return err
	}
	if current.SessionsValidAfter != nil &&
		(user.SessionsValidAfter == nil || !current.SessionsValidAfter.Equal(*user.SessionsValidAfter)) {
		return ErrSessionRenewal
	}
	return nil
}
