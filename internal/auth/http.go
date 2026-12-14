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

	user, err := s.VerifyCredentials(ctx, input)
	if err != nil {
		return respondError(ctx, err)
	}
	token, err := issueToken(ctx, user)
	if err != nil {
		return respondError(ctx, err)
	}
	if err := s.checkSignIn(ctx, user); err != nil {
		return respondError(ctx, err)
	}
	if err := s.audit.RecordLogin(ctx, user.ID, user.Username); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Header("Cache-Control", "no-store").Success().Json(token)
}

func respondError(ctx web.Context, err error) web.AbortableResponse {
	switch {
	case errors.Is(err, ErrInvalidCredentials), errors.Is(err, ErrUnauthenticated):
		return ctx.Response().Header("WWW-Authenticate", "Bearer").NoContent(http.StatusUnauthorized)
	case errors.Is(err, ErrSessionRenewal):
		return ctx.Response().Header("Retry-After", "1").NoContent(http.StatusServiceUnavailable)
	case errors.Is(err, users.ErrUnavailable):
		return ctx.Response().NoContent(http.StatusServiceUnavailable)
	default:
		facades.Log().Errorf("Operator authentication failed: %v", err)
		return ctx.Response().NoContent(http.StatusInternalServerError)
	}
}
