package roles

import (
	"errors"
	"net/http"
	"strconv"

	"github.com/PapilioVPN/core-api/internal/auth"
	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/contracts/route"
	"github.com/goravel/framework/facades"
)

func RegisterRoutes(router route.Router, s Service) {
	admin := router.Middleware(auth.Require(auth.SuperAdmin))
	admin.Get("/admin/roles", s.listHTTP)
	admin.Get("/admin/roles/{id}", s.getHTTP)
	admin.Post("/admin/roles", s.createHTTP)
	admin.Patch("/admin/roles/{id}", s.updateHTTP)
	admin.Delete("/admin/roles/{id}", s.deleteHTTP)
	admin.Post("/admin/roles/{id}/scopes", s.attachHTTP)
	admin.Patch("/admin/roles/{id}/scopes/{scope_id}", s.updateScopeHTTP)
	admin.Delete("/admin/roles/{id}/scopes/{scope_id}", s.detachHTTP)
}

func (s Service) listHTTP(ctx web.Context) web.Response {
	query := ListQuery{Page: 1, PerPage: 20}
	if err := ctx.Request().BindQuery(&query); err != nil {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	if result := validate(ctx, query, map[string]any{"q": "string|max:255"}); result != nil {
		return result
	}
	page, err := s.List(ctx, query)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Success().Json(page)
}

func (s Service) getHTTP(ctx web.Context) web.Response {
	id, idErr := strconv.ParseInt(ctx.Request().Route("id"), 10, 64)
	if idErr != nil || id < 1 {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	role, err := s.Get(ctx, id)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Success().Json(role)
}

func (s Service) createHTTP(ctx web.Context) web.Response {
	var input CreateInput
	if err := ctx.Request().Bind(&input); err != nil {
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	if result := validate(ctx, input, map[string]any{
		"key": "required|string|max:55", "title": "required|string|max:55",
	}); result != nil {
		return result
	}
	role, err := s.Create(ctx, input)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Json(http.StatusCreated, role)
}

func (s Service) updateHTTP(ctx web.Context) web.Response {
	id, idErr := strconv.ParseInt(ctx.Request().Route("id"), 10, 64)
	if idErr != nil || id < 1 {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	var fields map[string]any
	if err := ctx.Request().Bind(&fields); err != nil {
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	validator, err := facades.Validation().Make(ctx, fields, map[string]any{
		"key": "missing", "title": "sometimes|required|string|max:55",
		"description": "sometimes|nullable|string", "is_active": "sometimes|required|boolean",
	})
	if err != nil {
		return respondError(ctx, err)
	}
	if validator.Fails() {
		return ctx.Response().Json(http.StatusUnprocessableEntity, validator.Errors().All())
	}
	var patch Patch
	if err := validator.Bind(&patch); err != nil {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	_, patch.SetDescription = fields["description"]
	if err := s.Update(ctx, id, patch); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().NoContent()
}

func (s Service) deleteHTTP(ctx web.Context) web.Response {
	id, idErr := strconv.ParseInt(ctx.Request().Route("id"), 10, 64)
	if idErr != nil || id < 1 {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	if err := s.Delete(ctx, id); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().NoContent()
}

func validate(ctx web.Context, input any, rules map[string]any) web.Response {
	validator, err := facades.Validation().Make(ctx, input, rules)
	if err != nil {
		return respondError(ctx, err)
	}
	if validator.Fails() {
		return ctx.Response().Json(http.StatusUnprocessableEntity, validator.Errors().All())
	}
	return nil
}

func respondError(ctx web.Context, err error) web.Response {
	switch {
	case errors.Is(err, ErrNotFound), errors.Is(err, ErrReference):
		return ctx.Response().NoContent(http.StatusNotFound)
	case errors.Is(err, ErrKeyTaken), errors.Is(err, ErrScopeBound), errors.Is(err, ErrInUse):
		return ctx.Response().NoContent(http.StatusConflict)
	case errors.Is(err, ErrInvalidPage), errors.Is(err, ErrInvalidKey), errors.Is(err, ErrInvalidTitle),
		errors.Is(err, ErrEmptyPatch), errors.Is(err, ErrPermissions):
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	case errors.Is(err, ErrUnavailable):
		return ctx.Response().NoContent(http.StatusServiceUnavailable)
	default:
		facades.Log().Errorf("Role operation failed: %v", err)
		return ctx.Response().NoContent(http.StatusInternalServerError)
	}
}
