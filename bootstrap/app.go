package bootstrap

import (
	"github.com/PapilioVPN/core-api/config"
	app "github.com/goravel/framework/contracts/foundation"
	"github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/facades"
	"github.com/goravel/framework/foundation"
	frameworkhttp "github.com/goravel/framework/http"
	"github.com/goravel/framework/log"
	"github.com/goravel/framework/route"
	"github.com/goravel/framework/validation"
	"github.com/goravel/framework/view"
	"github.com/goravel/gin"
)

func Boot() app.Application {
	return foundation.Setup().
		WithConfig(config.Boot).
		WithProviders(func() []app.ServiceProvider {
			return []app.ServiceProvider{
				&log.ServiceProvider{},
				&frameworkhttp.ServiceProvider{},
				&validation.ServiceProvider{},
				&view.ServiceProvider{},
				&route.ServiceProvider{},
				&gin.ServiceProvider{},
			}
		}).
		WithRouting(func() {
			facades.Route().Get("/health/live", func(ctx http.Context) http.Response {
				return ctx.Response().Success().Json(http.Json{"status": "ok"})
			})
		}).
		Create()
}
