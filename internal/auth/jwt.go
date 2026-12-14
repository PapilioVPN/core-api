package auth

import (
	"errors"

	"github.com/PapilioVPN/core-api/internal/users"
	"github.com/goravel/framework/contracts/http"
	goravelerrors "github.com/goravel/framework/errors"
	"github.com/goravel/framework/facades"
)

var ErrUnauthenticated = errors.New("authentication required")

func issueToken(ctx http.Context, user users.User) (Token, error) {
	value, err := facades.Auth(ctx).Login(&user)
	return Token{AccessToken: value, TokenType: "bearer"}, err
}

// CurrentUser resolves the active account from the request's bearer token.
func CurrentUser(ctx http.Context) (users.User, error) {
	var user users.User
	guard := facades.Auth(ctx)
	if _, err := guard.Parse(ctx.Request().Header("Authorization")); err != nil {
		return user, ErrUnauthenticated
	}
	err := guard.User(&user)
	if errors.Is(err, goravelerrors.OrmRecordNotFound) || err == nil && !user.IsActive {
		return users.User{}, ErrUnauthenticated
	}
	return user, err
}
