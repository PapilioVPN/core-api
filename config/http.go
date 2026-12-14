package config

import (
	"github.com/goravel/framework/contracts/route"
	"github.com/goravel/framework/facades"
	gin "github.com/goravel/gin/facades"
)

func Boot() {
	database()
	auth()
	config := facades.Config()
	config.Add("app", map[string]any{
		"name": "PapilioVPN Core API",
		"key":  config.Env("APP_KEY", ""),
	})
	config.Add("http", map[string]any{
		"default": "gin",
		"host":    "127.0.0.1",
		"port":    config.Env("CORE_API_PORT", "8080"),
		"drivers": map[string]any{
			"gin": map[string]any{
				"body_limit": 16,
				"route": func() (route.Route, error) {
					return gin.Route("gin"), nil
				},
			},
		},
	})
}
