package account

import (
	"errors"
	"net/http"

	"github.com/PapilioVPN/core-api/internal/audit"
	"github.com/PapilioVPN/core-api/internal/auth"
	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/contracts/route"
	"github.com/goravel/framework/facades"
	"github.com/goravel/framework/http/middleware"
)

func RegisterRoutes(router route.Router, s Service) {
	router.Get("/admin/account/me", profileHTTP)
	router.Middleware(middleware.Throttle("login")).Patch("/admin/account/me/password", s.changePasswordHTTP)
}

func profileHTTP(ctx web.Context) web.Response {
	user, err := auth.CurrentUser(ctx)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Header("Cache-Control", "no-store").Success().Json(user)
}

func (s Service) changePasswordHTTP(ctx web.Context) web.Response {
	user, err := auth.CurrentUser(ctx)
	if err != nil {
		return respondError(ctx, err)
	}
	var input PasswordChange
	if err := ctx.Request().Bind(&input); err != nil {
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	if err := s.ChangePassword(ctx, user, input); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().NoContent()
}

func respondError(ctx web.Context, err error) web.Response {
	switch {
	case errors.Is(err, auth.ErrUnauthenticated):
		return ctx.Response().Header("WWW-Authenticate", "Bearer").NoContent(http.StatusUnauthorized)
	case errors.Is(err, ErrInvalidPassword):
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	case errors.Is(err, ErrWrongPassword):
		return ctx.Response().NoContent(http.StatusForbidden)
	case errors.Is(err, ErrCredentialChanged):
		return ctx.Response().NoContent(http.StatusConflict)
	case errors.Is(err, audit.ErrUnavailable):
		return ctx.Response().NoContent(http.StatusServiceUnavailable)
	default:
		facades.Log().Errorf("Account operation failed: %v", err)
		return ctx.Response().NoContent(http.StatusInternalServerError)
	}
}
