package bootstrap

import (
	"context"
	"errors"
	"fmt"
	"net"
	"net/http"
	"time"

	"github.com/PapilioVPN/core-api/config"
	"github.com/PapilioVPN/core-api/database/migrations"
	"github.com/PapilioVPN/core-api/docs"
	"github.com/PapilioVPN/core-api/internal/auth"
	"github.com/PapilioVPN/core-api/internal/httpapi"
	"github.com/PapilioVPN/core-api/internal/roles"
	"github.com/PapilioVPN/core-api/internal/users"
	frameworkauth "github.com/goravel/framework/auth"
	"github.com/goravel/framework/cache"
	"github.com/goravel/framework/contracts/console"
	app "github.com/goravel/framework/contracts/foundation"
	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/facades"
	"github.com/goravel/framework/foundation"
	"github.com/goravel/framework/hash"
	frameworkhttp "github.com/goravel/framework/http"
	"github.com/goravel/framework/http/limit"
	"github.com/goravel/framework/http/middleware"
	"github.com/goravel/framework/log"
	"github.com/goravel/framework/route"
	"github.com/goravel/framework/validation"
	"github.com/goravel/framework/view"
	"github.com/goravel/gin"
	"github.com/jackc/pgx/v5/pgxpool"
)

func RunDevelopment(ctx context.Context, cfg config.Development) error {
	poolConfig, err := pgxpool.ParseConfig(cfg.DatabaseURL)
	if err != nil {
		return errors.New("invalid DATABASE_URL")
	}
	poolConfig.MaxConns = 8
	setup, cancel := context.WithTimeout(ctx, 10*time.Second)
	defer cancel()
	pool, err := pgxpool.NewWithConfig(setup, poolConfig)
	if err != nil {
		return fmt.Errorf("open PostgreSQL pool: %w", err)
	}
	defer pool.Close()

	if err := migrations.Up(setup, pool); err != nil {
		return err
	}
	cancel()
	newApplication(cfg, pool, nil).Start()
	return nil
}

func newApplication(cfg config.Development, pool *pgxpool.Pool, authenticate web.Middleware) app.Application {
	return foundation.Setup().
		WithConfig(cfg.Register).
		WithProviders(func() []app.ServiceProvider {
			return []app.ServiceProvider{
				&log.ServiceProvider{}, &frameworkhttp.ServiceProvider{}, &validation.ServiceProvider{},
				&view.ServiceProvider{}, &route.ServiceProvider{}, &gin.ServiceProvider{},
				&cache.ServiceProvider{}, &hash.ServiceProvider{}, &frameworkauth.ServiceProvider{},
			}
		}).
		WithCommands(func() []console.Command {
			return []console.Command{users.AdminCommand{Pool: pool}}
		}).
		WithCallback(func() {
			roles.RegisterAssignmentGates(facades.Gate())
			facades.RateLimiter().For("admin-login", func(ctx web.Context) web.Limit {
				host, _, err := net.SplitHostPort(ctx.Request().Origin().RemoteAddr)
				if err != nil {
					host = ctx.Request().Origin().RemoteAddr
				}
				return limit.PerMinute(10).By(host).Response(func(ctx web.Context) {
					if response, ok := httpapi.Failure(ctx, http.StatusTooManyRequests, "rate_limited").(web.AbortableResponse); ok {
						_ = response.Abort()
					}
				})
			})
		}).
		WithRouting(func() {
			router := facades.Route()
			router.Get("/health/live", func(ctx web.Context) web.Response {
				return ctx.Response().Success().Json(web.Json{"status": "ok"})
			})
			docs.RegisterRoutes(router)
			service := auth.NewService(auth.NewRepository(pool), facades.Hash(), cfg.AppKey)
			auth.RegisterRoutes(router, service, middleware.Throttle("admin-login"))
			if authenticate == nil {
				authenticate = auth.Middleware{Service: service}
			}
			RegisterAccess(router, pool, authenticate)
		}).
		Create()
}
