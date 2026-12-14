package config

import (
	"github.com/goravel/framework/contracts/database/driver"
	"github.com/goravel/framework/facades"
	postgres "github.com/goravel/postgres/facades"
)

func database() {
	config := facades.Config()
	config.Add("database", map[string]any{
		"default": "postgres",
		"connections": map[string]any{
			"postgres": map[string]any{
				"dsn":      config.Env("DATABASE_URL", ""),
				"database": config.Env("DB_DATABASE", "core_api"),
				"host":     config.Env("DB_HOST", "127.0.0.1"),
				"port":     config.Env("DB_PORT", "5432"),
				"username": config.Env("DB_USERNAME", "postgres"),
				"password": config.Env("DB_PASSWORD", ""),
				"sslmode":  config.Env("DB_SSLMODE", "prefer"),
				"via": func() (driver.Driver, error) {
					return postgres.Postgres("postgres")
				},
			},
		},
		"migrations": map[string]any{"table": "migrations"},
		"pool":       map[string]any{"max_idle_conns": 2, "max_open_conns": 8},
	})
}
