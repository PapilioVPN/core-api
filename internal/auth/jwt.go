package auth

import (
	"crypto/rand"
	"errors"
	"strings"

	"github.com/PapilioVPN/core-api/internal/users"
	"github.com/goravel/framework/contracts/http"
	goravelerrors "github.com/goravel/framework/errors"
	"github.com/goravel/framework/facades"
)

var (
	ErrUnauthenticated = errors.New("authentication required")
	ErrSessionRenewal  = errors.New("retry sign-in after the session cutoff")
)

const sessionPrefix = "s_"

func issueToken(ctx http.Context) (Token, Session, error) {
	accessKey := sessionPrefix + rand.Text()
	refresh := rand.Text()
	guard := facades.Auth(ctx)
	access, err := guard.LoginUsingID(accessKey)
	if err != nil {
		return Token{}, Session{}, err
	}
	payload, err := guard.Parse(access)
	if err != nil {
		return Token{}, Session{}, err
	}
	return Token{AccessToken: access, RefreshToken: refresh, TokenType: "bearer", AccessExpiresAt: payload.ExpireAt},
		Session{AccessKey: accessKey, RefreshHash: hashRefresh(refresh), CreatedAt: payload.IssuedAt}, nil
}

// CurrentUser resolves the active account from the request's bearer token.
func CurrentUser(ctx http.Context) (users.User, error) {
	var user users.User
	guard := facades.Auth(ctx)
	payload, err := guard.Parse(ctx.Request().Header("Authorization"))
	if err != nil {
		return user, ErrUnauthenticated
	}
	if strings.HasPrefix(payload.Key, sessionPrefix) {
		return NewPostgres(facades.Orm()).User(ctx, payload.Key)
	}
	err = guard.User(&user)
	if errors.Is(err, goravelerrors.OrmRecordNotFound) || err == nil && !user.IsActive {
		return users.User{}, ErrUnauthenticated
	}
	if err == nil && user.SessionsValidAfter != nil && payload.IssuedAt.Before(*user.SessionsValidAfter) {
		return users.User{}, ErrUnauthenticated
	}
	return user, err
}
