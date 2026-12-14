package config

import "github.com/goravel/framework/facades"

func auth() {
	config := facades.Config()
	config.Add("auth", map[string]any{
		"defaults": map[string]any{"guard": "admin"},
		"guards": map[string]any{
			"admin": map[string]any{"driver": "jwt", "provider": "users"},
		},
		"providers": map[string]any{
			"users": map[string]any{"driver": "orm"},
		},
	})
	config.Add("jwt", map[string]any{
		"secret": config.Env("JWT_SECRET", ""),
		"ttl":    60,
	})
	config.Add("hashing", map[string]any{
		"driver":   "argon2id",
		"argon2id": map[string]any{"memory": 32768, "time": 2, "threads": 1},
	})
	config.Add("cache", map[string]any{
		"default": "memory",
		"stores":  map[string]any{"memory": map[string]any{"driver": "memory"}},
	})
}
