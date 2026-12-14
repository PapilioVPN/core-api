package roles

import (
	"net/http"
	"strconv"

	web "github.com/goravel/framework/contracts/http"
)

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
	if err := s.AttachScope(ctx, roleID, input.ScopeID, input.Permissions); err != nil {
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
	if err := s.UpdateScope(ctx, roleID, scopeID, input.Permissions); err != nil {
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
	if err := s.DetachScope(ctx, roleID, scopeID); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().NoContent()
}
