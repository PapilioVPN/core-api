package docs

import (
	_ "embed"
	"net/http"

	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/contracts/route"
	httpSwagger "github.com/swaggo/http-swagger/v2"
)

//go:embed openapi.yaml
var spec []byte

func RegisterRoutes(router route.Router) {
	router.Get("/openapi.yaml", func(ctx web.Context) web.Response {
		return ctx.Response().Data(http.StatusOK, "application/yaml; charset=utf-8", spec)
	})
	ui := httpSwagger.Handler(httpSwagger.URL("/openapi.yaml"), httpSwagger.DeepLinking(true))
	router.Get("/swagger/*any", func(ctx web.Context) web.Response {
		ui(ctx.Response().Writer(), ctx.Request().Origin())
		return nil
	})
}
