package auth

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"time"

	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/PapilioVPN/core-api/internal/users"
	"github.com/goravel/framework/contracts/hash"
	"github.com/goravel/framework/contracts/http"
	goravelerrors "github.com/goravel/framework/errors"
)

var (
	ErrInvalidCredentials = errors.New("invalid username or password")
	ErrRefreshInput       = errors.New("invalid refresh credential")
)

const sessionTTL = 7 * 24 * time.Hour

// Keep the cost of unsuccessful lookups comparable to password verification.
const dummyHash = "$argon2id$v=19$m=32768,t=2,p=1$AAAAAAAAAAAAAAAAAAAAAA$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"

type Service struct {
	users users.Service
	hash  hash.Hash
	repo  Postgres
}

func NewService(accounts users.Service, hasher hash.Hash, repo Postgres) Service {
	return Service{users: accounts, hash: hasher, repo: repo}
}

func (s Service) Login(ctx http.Context, input Credentials) (Token, error) {
	user, err := s.verifyCredentials(ctx, input)
	if err != nil {
		return Token{}, err
	}
	pair, session, err := issueToken(ctx)
	if err != nil {
		return Token{}, err
	}
	if user.SessionsValidAfter != nil && session.CreatedAt.Before(*user.SessionsValidAfter) {
		return Token{}, ErrSessionRenewal
	}
	if err := s.checkSignIn(ctx, user); err != nil {
		return Token{}, err
	}
	session.UserID = user.ID
	session.ExpiresAt = session.CreatedAt.Add(sessionTTL)
	if err := s.repo.Create(ctx, session, audit.Event{
		ActorID: &user.ID, ActorUsername: &user.Username,
		ResourceType: "user", ResourceID: user.ID, Action: "login",
	}); err != nil {
		return Token{}, err
	}
	pair.RefreshExpiresAt = session.ExpiresAt
	return pair, nil
}

func (s Service) Refresh(ctx http.Context, input Refresh) (Token, error) {
	if !validRefresh(input.Token) {
		return Token{}, ErrRefreshInput
	}
	pair, session, err := issueToken(ctx)
	if err != nil {
		return Token{}, err
	}
	expires, err := s.repo.Rotate(ctx, hashRefresh(input.Token), session)
	if err != nil {
		return Token{}, err
	}
	pair.RefreshExpiresAt = expires
	if expires.Before(pair.AccessExpiresAt) {
		pair.AccessExpiresAt = expires
	}
	return pair, nil
}

func (s Service) Logout(ctx context.Context, input Refresh) error {
	if !validRefresh(input.Token) {
		return ErrRefreshInput
	}
	return s.repo.Delete(ctx, hashRefresh(input.Token))
}

func hashRefresh(token string) string {
	digest := sha256.Sum256([]byte(token))
	return hex.EncodeToString(digest[:])
}

func validRefresh(token string) bool { return len(token) > 0 && len(token) <= 128 }

func (s Service) verifyCredentials(ctx context.Context, credentials Credentials) (users.User, error) {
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
