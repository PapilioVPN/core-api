package bootstrap

import (
	"github.com/PapilioVPN/core-api/internal/roles"
	"github.com/PapilioVPN/core-api/internal/scopes"
	"github.com/PapilioVPN/core-api/internal/users"
	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/contracts/route"
	"github.com/goravel/framework/http/middleware"
	"github.com/jackc/pgx/v5/pgxpool"
)

// RegisterAccess mounts access management behind its authentication middleware.
func RegisterAccess(router route.Router, pool *pgxpool.Pool, authenticate web.Middleware) {
	admin := router.Prefix("/admin").Middleware(authenticate, middleware.Throttle("admin-access"))
	roleService := roles.NewService(roles.NewRepository(pool))
	userService := users.NewService(users.NewRepository(pool), roleService)
	roles.RegisterRoutes(admin, roleService)
	users.RegisterRoutes(admin, userService)
	scopes.RegisterRoutes(admin, scopes.NewService(scopes.NewRepository(pool)))
}
