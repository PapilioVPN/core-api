package bootstrap

import (
	"net"

	"github.com/PapilioVPN/core-api/config"
	"github.com/PapilioVPN/core-api/database/migrations"
	"github.com/PapilioVPN/core-api/internal/account"
	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/PapilioVPN/core-api/internal/auth"
	"github.com/PapilioVPN/core-api/internal/grants"
	"github.com/PapilioVPN/core-api/internal/roles"
	"github.com/PapilioVPN/core-api/internal/scopes"
	"github.com/PapilioVPN/core-api/internal/users"
	frameworkauth "github.com/goravel/framework/auth"
	"github.com/goravel/framework/cache"
	"github.com/goravel/framework/contracts/console"
	"github.com/goravel/framework/contracts/database/schema"
	app "github.com/goravel/framework/contracts/foundation"
	"github.com/goravel/framework/contracts/foundation/configuration"
	"github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/database"
	"github.com/goravel/framework/facades"
	"github.com/goravel/framework/foundation"
	"github.com/goravel/framework/hash"
	frameworkhttp "github.com/goravel/framework/http"
	"github.com/goravel/framework/http/limit"
	"github.com/goravel/framework/log"
	"github.com/goravel/framework/route"
	"github.com/goravel/framework/validation"
	"github.com/goravel/framework/view"
	"github.com/goravel/gin"
	"github.com/goravel/postgres"
)

func Boot() app.Application {
	return foundation.Setup().
		WithConfig(config.Boot).
		WithMiddleware(func(m configuration.Middleware) {
			m.Append(jsonRequests{})
		}).
		WithProviders(func() []app.ServiceProvider {
			return []app.ServiceProvider{
				&log.ServiceProvider{},
				&frameworkhttp.ServiceProvider{},
				&validation.ServiceProvider{},
				&view.ServiceProvider{},
				&route.ServiceProvider{},
				&gin.ServiceProvider{},
				&database.ServiceProvider{},
				&postgres.ServiceProvider{},
				&frameworkauth.ServiceProvider{},
				&cache.ServiceProvider{},
				&hash.ServiceProvider{},
			}
		}).
		WithMigrations(func() []schema.Migration {
			return []schema.Migration{
				migrations.CreateUsers{},
				migrations.CreateScopes{},
				migrations.CreateRoles{},
				migrations.CreateRoleScopes{},
				migrations.AddRoleToUsers{},
				migrations.AddOperatorProfile{},
				migrations.CreateAccessAudit{},
				migrations.CreateAuthSessions{},
			}
		}).
		WithCommands(func() []console.Command {
			return []console.Command{users.AdminCmd{Users: userService()}}
		}).
		WithCallback(func() {
			facades.RateLimiter().For("login", func(ctx http.Context) http.Limit {
				return limit.PerMinute(10).By(clientIP(ctx))
			})
			facades.RateLimiter().For("session", func(ctx http.Context) http.Limit {
				return limit.PerMinute(30).By(clientIP(ctx))
			})
		}).
		WithRouting(func() {
			router := facades.Route()
			router.Get("/health/live", func(ctx http.Context) http.Response {
				return ctx.Response().Success().Json(http.Json{"status": "ok"})
			})
			db, hasher := facades.Orm(), facades.Hash()
			operators := users.NewService(users.NewPostgres(db), hasher)
			permissions := grants.NewService(grants.NewPostgres(db))
			roleService := roles.NewService(roles.NewPostgres(db), permissions)
			trail := audit.NewService(audit.NewPostgres(db))
			manage := auth.Require(auth.SuperAdmin)
			registerAccessGates(facades.Gate(), permissions)
			auth.RegisterRoutes(router, auth.NewService(operators, hasher, auth.NewPostgres(db)))
			account.RegisterRoutes(router, account.NewService(account.NewPostgres(db), hasher))
			users.RegisterRoutes(router, operators, auth.Require(users.ReadAbility), manage)
			roles.RegisterRoutes(router, roleService, manage)
			grants.RegisterRoutes(router, permissions, manage)
			audit.RegisterRoutes(router, trail, auth.Require(audit.ReadAbility))
			scopes.RegisterRoutes(router, scopes.NewService(scopes.NewPostgres(facades.Orm())))
		}).
		Create()
}

func userService() users.Service {
	return users.NewService(users.NewPostgres(facades.Orm()), facades.Hash())
}

func clientIP(ctx http.Context) string {
	address := ctx.Request().Origin().RemoteAddr
	if host, _, err := net.SplitHostPort(address); err == nil {
		return host
	}
	return address
}
