package auth

import (
	"context"
	"net/http"

	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/PapilioVPN/core-api/internal/users"
	gate "github.com/goravel/framework/auth/access"
	"github.com/goravel/framework/contracts/auth/access"
	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/facades"
)

const SuperAdmin = "super-admin"

func RegisterSuperAdminGate(g access.Gate) {
	g.Define(SuperAdmin, func(_ context.Context, args map[string]any) access.Response {
		user, ok := args["user"].(users.User)
		if ok && user.IsSuperAdmin {
			return gate.NewAllowResponse()
		}
		return gate.NewDenyResponse("A super administrator is required")
	})
}

type Require string

func (ability Require) Signature() string { return string(ability) }

func (ability Require) Handle(ctx web.Context) {
	user, err := CurrentUser(ctx)
	if err != nil {
		_ = respondError(ctx, err).Abort()
		return
	}
	if facades.Gate().WithContext(ctx).Denies(string(ability), map[string]any{"user": user}) {
		_ = ctx.Response().NoContent(http.StatusForbidden).Abort()
		return
	}
	ctx.WithContext(audit.WithActor(ctx.Request().Origin().Context(), user.ID, user.Username))
	ctx.Request().Next()
}
