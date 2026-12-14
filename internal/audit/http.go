package audit

import (
	"errors"
	"net/http"
	"strconv"

	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/contracts/route"
	"github.com/goravel/framework/facades"
)

const ReadAbility = "audit.read"

func RegisterRoutes(router route.Router, s Service, read web.Middleware) {
	admin := router.Middleware(read)
	admin.Get("/admin/audit", s.listHTTP)
	admin.Get("/admin/audit/{id}", s.getHTTP)
	admin.Get("/admin/users/{id}/audit", s.listHTTP)
}

func (s Service) listHTTP(ctx web.Context) web.Response {
	query := ListQuery{Page: 1, PerPage: 20}
	if err := ctx.Request().BindQuery(&query); err != nil {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	if parent := ctx.Request().Route("id"); parent != "" {
		id, err := strconv.ParseInt(parent, 10, 64)
		if err != nil || id < 1 || query.ActorID != nil && *query.ActorID != id {
			return ctx.Response().NoContent(http.StatusUnprocessableEntity)
		}
		query.ActorID = &id
	}
	page, err := s.List(ctx, query)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Header("Cache-Control", "no-store").Success().Json(page)
}

func (s Service) getHTTP(ctx web.Context) web.Response {
	id, err := strconv.ParseInt(ctx.Request().Route("id"), 10, 64)
	if err != nil || id < 1 {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	event, err := s.Get(ctx, id)
	if err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().Header("Cache-Control", "no-store").Success().Json(event)
}

func respondError(ctx web.Context, err error) web.Response {
	switch {
	case errors.Is(err, ErrInvalidQuery):
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	case errors.Is(err, ErrNotFound):
		return ctx.Response().NoContent(http.StatusNotFound)
	case errors.Is(err, ErrUnavailable):
		return ctx.Response().NoContent(http.StatusServiceUnavailable)
	default:
		facades.Log().Errorf("Audit read failed: %v", err)
		return ctx.Response().NoContent(http.StatusInternalServerError)
	}
}
