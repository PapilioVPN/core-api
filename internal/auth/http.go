package auth

import (
	"errors"
	"net/http"

	"github.com/PapilioVPN/core-api/internal/users"
	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/contracts/route"
	"github.com/goravel/framework/facades"
	"github.com/goravel/framework/http/middleware"
)

func RegisterRoutes(router route.Router, service Service) {
	router.Middleware(middleware.Throttle("login")).Post("/admin/auth/tokens", service.loginHTTP)
	sessions := router.Middleware(middleware.Throttle("session"))
	sessions.Post("/admin/auth/refresh-tokens", service.refreshHTTP)
	sessions.Delete("/admin/auth/refresh-tokens", service.logoutHTTP)
}

func (s Service) loginHTTP(ctx web.Context) web.Response {
	var input Credentials
	if err := ctx.Request().Bind(&input); err != nil {
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	rules := map[string]any{
		"username": "required|string|max:64",
		"password": "required|string|max:128",
	}
	validator, err := facades.Validation().Make(ctx, input, rules)
	if err != nil {
		return respondError(ctx, err)
	}
	if validator.Fails() {
		return ctx.Response().Json(http.StatusUnprocessableEntity, validator.Errors().All())
	}
	if len(input.Password) > 128 {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}

	token, err := s.Login(ctx, input)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Header("Cache-Control", "no-store").Success().Json(token)
}

func (s Service) refreshHTTP(ctx web.Context) web.Response {
	var input Refresh
	if err := ctx.Request().Bind(&input); err != nil {
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	token, err := s.Refresh(ctx, input)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Header("Cache-Control", "no-store").Success().Json(token)
}

func (s Service) logoutHTTP(ctx web.Context) web.Response {
	var input Refresh
	if err := ctx.Request().Bind(&input); err != nil {
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	if err := s.Logout(ctx, input); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().NoContent()
}

func respondError(ctx web.Context, err error) web.AbortableResponse {
	switch {
	case errors.Is(err, ErrInvalidCredentials), errors.Is(err, ErrUnauthenticated):
		return ctx.Response().Header("WWW-Authenticate", "Bearer").NoContent(http.StatusUnauthorized)
	case errors.Is(err, ErrRefreshInput):
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	case errors.Is(err, ErrSessionRenewal):
		return ctx.Response().Header("Retry-After", "1").NoContent(http.StatusServiceUnavailable)
	case errors.Is(err, users.ErrUnavailable):
		return ctx.Response().NoContent(http.StatusServiceUnavailable)
	default:
		facades.Log().Errorf("Operator authentication failed: %v", err)
		return ctx.Response().NoContent(http.StatusInternalServerError)
	}
}
