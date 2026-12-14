package grants

import (
	"errors"
	"net/http"
	"strconv"

	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/contracts/route"
	"github.com/goravel/framework/facades"
)

func RegisterRoutes(router route.Router, s Service, manage web.Middleware) {
	admin := router.Middleware(manage)
	admin.Post("/admin/roles/{id}/scopes", s.attachHTTP)
	admin.Patch("/admin/roles/{id}/scopes/{scope_id}", s.updateScopeHTTP)
	admin.Delete("/admin/roles/{id}/scopes/{scope_id}", s.detachHTTP)
}

type attachInput struct {
	ScopeID     int64    `json:"scope_id"`
	Permissions []string `json:"permissions"`
}

func (s Service) attachHTTP(ctx web.Context) web.Response {
	roleID, idErr := strconv.ParseInt(ctx.Request().Route("id"), 10, 64)
	if idErr != nil || roleID < 1 {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	var input attachInput
	if err := ctx.Request().Bind(&input); err != nil {
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	if input.ScopeID <= 0 {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	if err := s.Attach(ctx, roleID, input.ScopeID, input.Permissions); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Json(http.StatusCreated, input)
}

func (s Service) updateScopeHTTP(ctx web.Context) web.Response {
	roleID, roleErr := strconv.ParseInt(ctx.Request().Route("id"), 10, 64)
	scopeID, scopeErr := strconv.ParseInt(ctx.Request().Route("scope_id"), 10, 64)
	if roleErr != nil || scopeErr != nil || roleID < 1 || scopeID < 1 {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	var input struct {
		Permissions []string `json:"permissions"`
	}
	if err := ctx.Request().Bind(&input); err != nil {
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	if err := s.Update(ctx, roleID, scopeID, input.Permissions); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().NoContent()
}

func (s Service) detachHTTP(ctx web.Context) web.Response {
	roleID, roleErr := strconv.ParseInt(ctx.Request().Route("id"), 10, 64)
	scopeID, scopeErr := strconv.ParseInt(ctx.Request().Route("scope_id"), 10, 64)
	if roleErr != nil || scopeErr != nil || roleID < 1 || scopeID < 1 {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	if err := s.Detach(ctx, roleID, scopeID); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().NoContent()
}

func respondError(ctx web.Context, err error) web.Response {
	switch {
	case errors.Is(err, ErrNotFound), errors.Is(err, ErrReference):
		return ctx.Response().NoContent(http.StatusNotFound)
	case errors.Is(err, ErrScopeBound):
		return ctx.Response().NoContent(http.StatusConflict)
	case errors.Is(err, ErrPermissions), errors.Is(err, ErrInvalidID):
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	case errors.Is(err, ErrUnavailable):
		return ctx.Response().NoContent(http.StatusServiceUnavailable)
	default:
		facades.Log().Errorf("Grant operation failed: %v", err)
		return ctx.Response().NoContent(http.StatusInternalServerError)
	}
}
