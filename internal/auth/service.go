package auth

import (
	"context"
	"errors"
	"fmt"
	"time"

	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/jackc/pgx/v5"
)

const sessionLifetime = 7 * 24 * time.Hour

// Match the configured work factor for attempts without an eligible credential.
const dummyHash = "$argon2id$v=19$m=32768,t=2,p=1$AAAAAAAAAAAAAAAAAAAAAA$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"

type PasswordVerifier interface {
	Check(value, hash string) bool
}

type Service struct {
	repo     *Repository
	verifier PasswordVerifier
	key      []byte
	slots    chan struct{}
}

func NewService(repo *Repository, verifier PasswordVerifier, appKey string) *Service {
	return &Service{
		repo: repo, verifier: verifier, key: accessKey(appKey), slots: make(chan struct{}, 2),
	}
}

func (s *Service) Login(ctx context.Context, username, password string) (TokenPair, error) {
	username, valid := identity.Username(username)
	if !valid || len(password) == 0 || len(password) > 128 {
		return TokenPair{}, ErrInvalidCredentials
	}
	credential, err := s.repo.credential(ctx, username)
	if err != nil && !errors.Is(err, pgx.ErrNoRows) {
		return TokenPair{}, fmt.Errorf("read login credential: %w", err)
	}

	eligible := err == nil && credential.Hash != nil && credential.canSignIn()
	hash := dummyHash
	if eligible {
		hash = *credential.Hash
	}
	select {
	case <-ctx.Done():
		return TokenPair{}, ctx.Err()
	case s.slots <- struct{}{}:
	default:
		return TokenPair{}, ErrLoginBusy
	}
	matches := s.verifier.Check(password, hash)
	<-s.slots
	if !eligible || !matches {
		return TokenPair{}, ErrInvalidCredentials
	}

	var pair TokenPair
	err = pgx.BeginFunc(ctx, s.repo.db, func(tx pgx.Tx) error {
		repo := NewRepository(tx)
		current, err := repo.lockCredential(ctx, credential.ID)
		if errors.Is(err, pgx.ErrNoRows) {
			return ErrInvalidCredentials
		}
		if err != nil {
			return fmt.Errorf("recheck login credential: %w", err)
		}
		if current.Hash == nil || *current.Hash != hash || !current.canSignIn() {
			return ErrInvalidCredentials
		}
		now := time.Now().UTC()
		session, err := repo.createSession(ctx, credential.ID, now.Add(sessionLifetime))
		if err != nil {
			return fmt.Errorf("create admin session: %w", err)
		}
		pair, err = s.issuePair(ctx, repo, session, now)
		return err
	})
	if err != nil {
		return TokenPair{}, err
	}
	return pair, nil
}

func (s *Service) Authenticate(ctx context.Context, raw string) (Profile, error) {
	userID, sessionID, err := s.verifyAccess(raw)
	if err != nil {
		return Profile{}, err
	}
	profile, err := s.repo.profile(ctx, userID, sessionID)
	if errors.Is(err, pgx.ErrNoRows) {
		return Profile{}, ErrSessionUnavailable
	}
	if err != nil {
		return Profile{}, fmt.Errorf("read admin session: %w", err)
	}
	if profile.RevokedAt != nil || !profile.ExpiresAt.After(time.Now()) || !profile.canSignIn() {
		return Profile{}, ErrSessionUnavailable
	}
	profile.Profile.sessionID = sessionID
	return profile.Profile, nil
}

func (s *Service) Refresh(ctx context.Context, token string) (TokenPair, error) {
	digest, err := refreshDigest(token)
	if err != nil {
		return TokenPair{}, err
	}

	var pair TokenPair
	err = pgx.BeginFunc(ctx, s.repo.db, func(tx pgx.Tx) error {
		repo := NewRepository(tx)
		record, err := lockedRefresh(ctx, repo, digest[:])
		if err != nil {
			return err
		}
		now := time.Now().UTC()
		if record.RevokedAt != nil || !record.ExpiresAt.After(now) || !record.canSignIn() {
			return ErrSessionUnavailable
		}
		if record.ConsumedAt != nil {
			return ErrRefreshUsed
		}
		if err := repo.consumeRefresh(ctx, digest[:], now); err != nil {
			return fmt.Errorf("consume refresh token: %w", err)
		}
		pair, err = s.issuePair(ctx, repo, record.session, now)
		return err
	})
	if err != nil {
		return TokenPair{}, err
	}
	return pair, nil
}

func (s *Service) Logout(ctx context.Context, token string) error {
	digest, err := refreshDigest(token)
	if err != nil {
		return err
	}
	return pgx.BeginFunc(ctx, s.repo.db, func(tx pgx.Tx) error {
		repo := NewRepository(tx)
		record, err := lockedRefresh(ctx, repo, digest[:])
		if err != nil {
			return err
		}
		now := time.Now().UTC()
		if !record.ExpiresAt.After(now) {
			return ErrSessionUnavailable
		}
		if record.ConsumedAt != nil {
			return ErrRefreshUsed
		}
		if record.RevokedAt != nil {
			return nil
		}
		return repo.revokeSession(ctx, record.ID, now)
	})
}

func lockedRefresh(ctx context.Context, repo *Repository, digest []byte) (refreshSession, error) {
	record, err := repo.lockRefresh(ctx, digest)
	if errors.Is(err, pgx.ErrNoRows) {
		return refreshSession{}, ErrSessionUnavailable
	}
	if err != nil {
		return refreshSession{}, fmt.Errorf("read refresh session: %w", err)
	}
	return record, nil
}

func (s *Service) issuePair(ctx context.Context, repo *Repository, record session, now time.Time) (TokenPair, error) {
	token, expiry, err := s.signAccess(record, now)
	if err != nil {
		return TokenPair{}, err
	}
	refresh, digest := newRefresh()
	if err := repo.createRefresh(ctx, digest[:], record.ID); err != nil {
		return TokenPair{}, fmt.Errorf("store refresh token: %w", err)
	}
	return TokenPair{
		AccessToken: token, RefreshToken: refresh,
		AccessExpiresAt: expiry, RefreshExpiresAt: record.ExpiresAt.UTC(),
	}, nil
}
