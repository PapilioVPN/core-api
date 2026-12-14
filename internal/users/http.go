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
	router.Middleware(read).Get("/admin/users", service.listHTTP)
	router.Middleware(read).Get("/admin/users/{id}", service.getHTTP)
	admin := router.Middleware(manage)
	admin.Post("/admin/users", service.createHTTP)
	admin.Patch("/admin/users/batch", service.batchActiveHTTP)
	admin.Delete("/admin/users/batch", service.batchDeleteHTTP)
	admin.Patch("/admin/users/{id}", service.updateHTTP)
	admin.Delete("/admin/users/{id}", service.deleteHTTP)
	admin.Patch("/admin/users/{id}/role", service.assignRoleHTTP)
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

func (s Service) listHTTP(ctx web.Context) web.Response {
	query := ListQuery{Page: 1, PerPage: 20}
	if err := ctx.Request().BindQuery(&query); err != nil {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	page, err := s.List(ctx, query)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Header("Cache-Control", "no-store").Success().Json(page)
}

func (s Service) createHTTP(ctx web.Context) web.Response {
	var input CreateInput
	if err := ctx.Request().Bind(&input); err != nil {
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	user, err := s.Create(ctx, input)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Header("Cache-Control", "no-store").Json(http.StatusCreated, user)
}

func (s Service) updateHTTP(ctx web.Context) web.Response {
	id, err := strconv.ParseInt(ctx.Request().Route("id"), 10, 64)
	if err != nil || id < 1 {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}

	var fields map[string]any
	if err := ctx.Request().Bind(&fields); err != nil {
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	validator, err := facades.Validation().Make(ctx, fields, map[string]any{
		"username":       "sometimes|required|string",
		"first_name":     "sometimes|nullable|string",
		"last_name":      "sometimes|nullable|string",
		"email":          "sometimes|nullable|string",
		"is_active":      "sometimes|required|boolean",
		"is_super_admin": "missing",
		"role_id":        "missing",
		"password":       "missing",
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
	_, patch.SetFirstName = fields["first_name"]
	_, patch.SetLastName = fields["last_name"]
	_, patch.SetEmail = fields["email"]
	user, err := s.Update(ctx, id, patch)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Header("Cache-Control", "no-store").Success().Json(user)
}

func (s Service) deleteHTTP(ctx web.Context) web.Response {
	id, err := strconv.ParseInt(ctx.Request().Route("id"), 10, 64)
	if err != nil || id < 1 {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	if err := s.Delete(ctx, id); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().NoContent()
}

func (s Service) batchActiveHTTP(ctx web.Context) web.Response {
	var input struct {
		IDs      []int64 `json:"ids"`
		IsActive *bool   `json:"is_active"`
	}
	if err := ctx.Request().Bind(&input); err != nil {
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	if input.IsActive == nil {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	if err := s.SetBatchActive(ctx, input.IDs, *input.IsActive); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().NoContent()
}

func (s Service) batchDeleteHTTP(ctx web.Context) web.Response {
	var input struct {
		IDs []int64 `json:"ids"`
	}
	if err := ctx.Request().Bind(&input); err != nil {
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	if err := s.DeleteBatch(ctx, input.IDs); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().NoContent()
}

func respondError(ctx web.Context, err error) web.Response {
	switch {
	case errors.Is(err, ErrNotFound):
		return ctx.Response().NoContent(http.StatusNotFound)
	case errors.Is(err, ErrInvalidInput):
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	case errors.Is(err, ErrRoleUnavailable), errors.Is(err, ErrLastAdmin), errors.Is(err, ErrUsernameTaken):
		return ctx.Response().NoContent(http.StatusConflict)
	case errors.Is(err, ErrUnavailable):
		return ctx.Response().NoContent(http.StatusServiceUnavailable)
	default:
		facades.Log().Errorf("User operation failed: %v", err)
		return ctx.Response().NoContent(http.StatusInternalServerError)
	}
}
