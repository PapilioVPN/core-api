package config

import (
	"errors"
	"os"
	"strconv"

	"github.com/goravel/framework/contracts/route"
	"github.com/goravel/framework/facades"
	ginfacades "github.com/goravel/gin/facades"
)

type Development struct {
	DatabaseURL string
	AppKey      string
	Port        int
}

func LoadDevelopment() (Development, error) {
	cfg := Development{
		DatabaseURL: os.Getenv("DATABASE_URL"),
		AppKey:      os.Getenv("APP_KEY"),
		Port:        8080,
	}
	if cfg.DatabaseURL == "" {
		return Development{}, errors.New("DATABASE_URL is required")
	}
	if len(cfg.AppKey) != 32 {
		return Development{}, errors.New("APP_KEY must be 32 bytes")
	}
	if raw := os.Getenv("CORE_API_PORT"); raw != "" {
		port, err := strconv.Atoi(raw)
		if err != nil || port < 1 || port > 65535 {
			return Development{}, errors.New("CORE_API_PORT must be between 1 and 65535")
		}
		cfg.Port = port
	}
	return cfg, nil
}

func (cfg Development) Register() {
	native := facades.Config()
	native.Add("app", map[string]any{
		"name": "PapilioVPN Core API", "env": "local", "debug": false, "timezone": "UTC", "key": cfg.AppKey,
	})
	native.Add("hashing", map[string]any{
		"driver":   "argon2id",
		"argon2id": map[string]any{"memory": 32768, "time": 2, "threads": 1},
	})
	native.Add("cache", map[string]any{
		"default": "memory",
		"stores":  map[string]any{"memory": map[string]any{"driver": "memory"}},
	})
	native.Add("http", map[string]any{
		"default": "gin", "host": "127.0.0.1", "port": strconv.Itoa(cfg.Port), "request_timeout": 10,
		"drivers": map[string]any{
			"gin": map[string]any{"route": func() (route.Route, error) {
				return ginfacades.Route("gin"), nil
			}},
		},
	})
}
