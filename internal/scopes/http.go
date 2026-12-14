package scopes

import (
	"errors"
	"mime"
	"net/http"
	"strconv"

	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/contracts/route"
	"github.com/goravel/framework/facades"
)

func RegisterRoutes(router route.Router, s Service) {
	admin := router.Middleware(manageScopes{})
	admin.Get("/admin/scopes", s.listHTTP)
	admin.Get("/admin/scopes/{id}", s.getHTTP)
	admin.Post("/admin/scopes", s.createHTTP)
	admin.Patch("/admin/scopes/{id}", s.updateHTTP)
	admin.Delete("/admin/scopes/{id}", s.deleteHTTP)
}

func (s Service) listHTTP(ctx web.Context) web.Response {
	query := ListQuery{Page: 1, PerPage: 20}
	if err := ctx.Request().BindQuery(&query); err != nil {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	if result := validate(ctx, query, map[string]any{"q": "string|max:255"}); result != nil {
		return result
	}
	result, err := s.List(ctx, query)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Success().Json(result)
}

func (s Service) getHTTP(ctx web.Context) web.Response {
	id, ok := routeID(ctx)
	if !ok {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	scope, err := s.Get(ctx, id)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Success().Json(scope)
}

func (s Service) createHTTP(ctx web.Context) web.Response {
	var input CreateInput
	if result := bindBody(ctx, &input); result != nil {
		return result
	}
	rules := map[string]any{
		"key":   "required|string|max:55",
		"title": "required|string|max:55",
	}
	if result := validate(ctx, input, rules); result != nil {
		return result
	}
	scope, err := s.Create(ctx, input)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Json(http.StatusCreated, scope)
}

func (s Service) updateHTTP(ctx web.Context) web.Response {
	id, ok := routeID(ctx)
	if !ok {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	var fields map[string]any
	if result := bindBody(ctx, &fields); result != nil {
		return result
	}
	rules := map[string]any{
		"key":         "missing",
		"title":       "sometimes|required|string|max:55",
		"description": "sometimes|nullable|string",
		"is_active":   "sometimes|required|boolean",
	}
	validator, err := facades.Validation().Make(ctx, fields, rules)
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
	id, ok := routeID(ctx)
	if !ok {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	if err := s.Delete(ctx, id); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().NoContent()
}

func routeID(ctx web.Context) (int64, bool) {
	id, err := strconv.ParseInt(ctx.Request().Route("id"), 10, 64)
	return id, err == nil && id > 0
}

func bindBody(ctx web.Context, dest any) web.Response {
	request := ctx.Request()
	mediaType, _, err := mime.ParseMediaType(request.Header("Content-Type"))
	if err != nil || mediaType != "application/json" {
		return ctx.Response().NoContent(http.StatusUnsupportedMediaType)
	}
	request.Origin().Body = http.MaxBytesReader(ctx.Response().Writer(), request.Origin().Body, 16<<10)
	if err := request.Bind(dest); err != nil {
		var limitError *http.MaxBytesError
		if errors.As(err, &limitError) {
			return ctx.Response().NoContent(http.StatusRequestEntityTooLarge)
		}
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	return nil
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

func respondError(ctx web.Context, err error) web.AbortableResponse {
	switch {
	case errors.Is(err, ErrNotFound):
		return ctx.Response().NoContent(http.StatusNotFound)
	case errors.Is(err, ErrKeyTaken):
		return ctx.Response().NoContent(http.StatusConflict)
	case errors.Is(err, ErrInvalidPage), errors.Is(err, ErrEmptyPatch),
		errors.Is(err, ErrInvalidKey), errors.Is(err, ErrInvalidTitle):
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	case errors.Is(err, ErrUnavailable):
		return ctx.Response().NoContent(http.StatusServiceUnavailable)
	default:
		facades.Log().Errorf("Scope operation failed: %v", err)
		return ctx.Response().NoContent(http.StatusInternalServerError)
	}
}
