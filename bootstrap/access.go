package bootstrap

import (
	"context"

	"github.com/PapilioVPN/core-api/internal/auth"
	"github.com/PapilioVPN/core-api/internal/grants"
	"github.com/PapilioVPN/core-api/internal/users"
	gate "github.com/goravel/framework/auth/access"
	"github.com/goravel/framework/contracts/auth/access"
	"github.com/goravel/framework/facades"
)

func registerAccessGates(g access.Gate, permissions grants.Service) {
	auth.RegisterSuperAdminGate(g)
	g.Define(users.ReadAbility, func(ctx context.Context, args map[string]any) access.Response {
		user, ok := args["user"].(users.User)
		if ok && user.IsSuperAdmin {
			return gate.NewAllowResponse()
		}
		if ok && user.RoleID != nil {
			allowed, err := permissions.Allows(ctx, *user.RoleID, "users", grants.Read)
			if err != nil {
				facades.Log().Errorf("Reading role permissions failed: %v", err)
			}
			if err == nil && allowed {
				return gate.NewAllowResponse()
			}
		}
		return gate.NewDenyResponse("User read permission is required")
	})
}
