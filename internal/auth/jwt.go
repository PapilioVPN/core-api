package auth

import (
	"errors"
	"time"

	"github.com/PapilioVPN/core-api/internal/users"
	"github.com/goravel/framework/contracts/http"
	goravelerrors "github.com/goravel/framework/errors"
	"github.com/goravel/framework/facades"
)

var (
	ErrUnauthenticated = errors.New("authentication required")
	ErrSessionRenewal  = errors.New("retry sign-in after the session cutoff")
)

func issueToken(ctx http.Context, user users.User) (Token, error) {
	if user.SessionsValidAfter != nil && time.Now().Truncate(time.Second).Before(*user.SessionsValidAfter) {
		return Token{}, ErrSessionRenewal
	}
	value, err := facades.Auth(ctx).Login(&user)
	return Token{AccessToken: value, TokenType: "bearer"}, err
}

// CurrentUser resolves the active account from the request's bearer token.
func CurrentUser(ctx http.Context) (users.User, error) {
	var user users.User
	guard := facades.Auth(ctx)
	payload, err := guard.Parse(ctx.Request().Header("Authorization"))
	if err != nil {
		return user, ErrUnauthenticated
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
