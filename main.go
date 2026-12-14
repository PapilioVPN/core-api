package main

import (
	"context"
	"log/slog"
	"os"

	"github.com/PapilioVPN/core-api/bootstrap"
	"github.com/PapilioVPN/core-api/config"
)

func main() {
	cfg, err := config.LoadDevelopment()
	if err == nil {
		err = bootstrap.RunDevelopment(context.Background(), cfg)
	}
	if err != nil {
		slog.Error("Core API development server stopped", "error", err)
		os.Exit(1)
	}
}
