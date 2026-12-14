package users

import (
	"errors"
	"net/http"
	"strconv"

	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/contracts/route"
	"github.com/goravel/framework/facades"
)

const ReadAbility = "users.read"

func RegisterRoutes(router route.Router, service Service, read, manage web.Middleware) {
	router.Middleware(read).Get("/admin/users/{id}", service.getHTTP)
	router.Middleware(manage).Patch("/admin/users/{id}/role", service.assignRoleHTTP)
}

func (s Service) getHTTP(ctx web.Context) web.Response {
	id, idErr := strconv.ParseInt(ctx.Request().Route("id"), 10, 64)
	if idErr != nil || id < 1 {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	user, err := s.Get(ctx, id)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Header("Cache-Control", "no-store").Success().Json(user)
}

func (s Service) assignRoleHTTP(ctx web.Context) web.Response {
	id, idErr := strconv.ParseInt(ctx.Request().Route("id"), 10, 64)
	if idErr != nil || id < 1 {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	var input struct {
		RoleID int64 `json:"role_id"`
	}
	if err := ctx.Request().Bind(&input); err != nil {
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	if input.RoleID <= 0 {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	if err := s.AssignRole(ctx, id, input.RoleID); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().NoContent()
}

func respondError(ctx web.Context, err error) web.Response {
	switch {
	case errors.Is(err, ErrNotFound):
		return ctx.Response().NoContent(http.StatusNotFound)
	case errors.Is(err, ErrRoleUnavailable):
		return ctx.Response().NoContent(http.StatusConflict)
	case errors.Is(err, ErrUnavailable):
		return ctx.Response().NoContent(http.StatusServiceUnavailable)
	default:
		facades.Log().Errorf("User operation failed: %v", err)
		return ctx.Response().NoContent(http.StatusInternalServerError)
	}
}
