package scopes

import (
	"context"
	"errors"
	"net/http"

	"github.com/PapilioVPN/core-api/internal/auth"
	"github.com/PapilioVPN/core-api/internal/users"
	gate "github.com/goravel/framework/auth/access"
	"github.com/goravel/framework/contracts/auth/access"
	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/facades"
)

const manageAbility = "scopes.manage"

func RegisterGate(g access.Gate) {
	g.Define(manageAbility, func(_ context.Context, args map[string]any) access.Response {
		user, ok := args["user"].(users.User)
		if ok && user.IsSuperAdmin {
			return gate.NewAllowResponse()
		}
		return gate.NewDenyResponse("Managing scopes requires a super administrator")
	})
}

type manageScopes struct{}

func (manageScopes) Signature() string { return manageAbility }

func (manageScopes) Handle(ctx web.Context) {
	user, err := auth.CurrentUser(ctx)
	if err != nil {
		if errors.Is(err, auth.ErrUnauthenticated) {
			ctx.Response().Header("WWW-Authenticate", "Bearer")
			_ = ctx.Response().NoContent(http.StatusUnauthorized).Abort()
		} else {
			_ = respondError(ctx, err).Abort()
		}
		return
	}
	if facades.Gate().WithContext(ctx).Denies(manageAbility, map[string]any{"user": user}) {
		_ = ctx.Response().NoContent(http.StatusForbidden).Abort()
		return
	}
	ctx.Request().Next()
}
