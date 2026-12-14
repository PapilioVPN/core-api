package auth

import (
	"errors"
	"time"

	"github.com/PapilioVPN/core-api/internal/identity"
)

var (
	ErrInvalidCredentials = errors.New("invalid username or password")
	ErrSessionUnavailable = errors.New("session unavailable")
	ErrRefreshUsed        = errors.New("refresh token already used")
	ErrLoginBusy          = errors.New("password verification is busy")
)

type TokenPair struct {
	AccessToken      string    `json:"access_token"`
	RefreshToken     string    `json:"refresh_token"`
	AccessExpiresAt  time.Time `json:"access_expires_at"`
	RefreshExpiresAt time.Time `json:"refresh_expires_at"`
}

type Profile struct {
	sessionID    string
	ID           int64          `json:"id"`
	Username     string         `json:"username"`
	FirstName    string         `json:"first_name"`
	LastName     string         `json:"last_name"`
	Email        *string        `json:"email"`
	RoleID       int64          `json:"role_id"`
	IsSuperAdmin bool           `json:"is_super_admin"`
	Scopes       map[string]int `json:"scopes"`
}

type accountState struct {
	userActive bool
	roleActive bool
	superAdmin bool
}

func (a accountState) canSignIn() bool {
	return a.userActive && (a.roleActive || a.superAdmin)
}

type credential struct {
	ID   int64
	Hash *string
	accountState
}

type session struct {
	ID        string
	UserID    int64
	ExpiresAt time.Time
	RevokedAt *time.Time
}

type refreshSession struct {
	session
	accountState
	ConsumedAt *time.Time
}

type profileState struct {
	Profile
	accountState
	ExpiresAt time.Time
	RevokedAt *time.Time
}

func (p Profile) actor() identity.Actor {
	return identity.Actor{UserID: p.ID, SessionID: p.sessionID, SuperAdmin: p.IsSuperAdmin, Grants: p.Scopes}
}
