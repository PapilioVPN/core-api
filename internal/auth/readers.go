package auth

import (
	"context"
	_ "embed"
	"errors"
	"time"

	"github.com/PapilioVPN/core-api/internal/identity"

	"github.com/jackc/pgx/v5"
)

var (
	//go:embed sql/credential.sql
	credentialSQL string
	//go:embed sql/lock_credential.sql
	lockCredentialSQL string
	//go:embed sql/lock_refresh.sql
	lockRefreshSQL string
	//go:embed sql/profile.sql
	profileSQL string
)

func (r *Repository) credential(ctx context.Context, username string) (credential, error) {
	return scanCredential(r.db.QueryRow(ctx, credentialSQL, username))
}

func (r *Repository) lockCredential(ctx context.Context, userID int64) (credential, error) {
	return scanCredential(r.db.QueryRow(ctx, lockCredentialSQL, userID))
}

func scanCredential(row pgx.Row) (credential, error) {
	var c credential
	err := row.Scan(&c.ID, &c.Hash, &c.userActive, &c.roleActive, &c.superAdmin)
	return c, err
}

func (r *Repository) lockRefresh(ctx context.Context, digest []byte) (refreshSession, error) {
	var s refreshSession
	err := r.db.QueryRow(ctx, lockRefreshSQL, digest).Scan(
		&s.ID, &s.UserID, &s.ExpiresAt, &s.RevokedAt, &s.ConsumedAt,
		&s.userActive, &s.roleActive, &s.superAdmin,
	)
	return s, err
}

func (r *Repository) profile(ctx context.Context, userID int64, sessionID string) (profileState, error) {
	var p profileState
	err := r.db.QueryRow(ctx, profileSQL, sessionID, userID).Scan(
		&p.ID, &p.Username, &p.FirstName, &p.LastName, &p.Email, &p.RoleID,
		&p.IsSuperAdmin, &p.userActive, &p.roleActive, &p.ExpiresAt, &p.RevokedAt, &p.Scopes,
	)
	p.superAdmin = p.IsSuperAdmin
	return p, err
}

func (r *Repository) activeProfile(ctx context.Context, userID int64, sessionID string) (Profile, error) {
	if userID < 1 || sessionID == "" {
		return Profile{}, ErrSessionUnavailable
	}
	profile, err := r.profile(ctx, userID, sessionID)
	if errors.Is(err, pgx.ErrNoRows) {
		return Profile{}, ErrSessionUnavailable
	}
	if err != nil {
		return Profile{}, err
	}
	if profile.RevokedAt != nil || !profile.ExpiresAt.After(time.Now()) || !profile.canSignIn() {
		return Profile{}, ErrSessionUnavailable
	}
	profile.Profile.sessionID = sessionID
	return profile.Profile, nil
}

func (r *Repository) SessionActor(ctx context.Context, actor identity.Actor) (identity.Actor, error) {
	profile, err := r.activeProfile(ctx, actor.UserID, actor.SessionID)
	if errors.Is(err, ErrSessionUnavailable) {
		return identity.Actor{}, identity.ErrUnauthenticated
	}
	if err != nil {
		return identity.Actor{}, err
	}
	return profile.actor(), nil
}
