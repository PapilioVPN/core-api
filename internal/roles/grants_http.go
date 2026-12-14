package roles

import (
	"net/http"

	"github.com/PapilioVPN/core-api/internal/httpinput"
	web "github.com/goravel/framework/contracts/http"
)

type attachInput struct {
	ScopeID     int64    `json:"scope_id"`
	Permissions []string `json:"permissions"`
}

func (s Service) attachHTTP(ctx web.Context) web.Response {
	roleID, ok := httpinput.ID(ctx, "id")
	if !ok {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	var input attachInput
	if result := httpinput.BindJSON(ctx, &input, 4096); result != nil {
		return result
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
	roleID, roleOK := httpinput.ID(ctx, "id")
	scopeID, scopeOK := httpinput.ID(ctx, "scope_id")
	if !roleOK || !scopeOK {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	var input struct {
		Permissions []string `json:"permissions"`
	}
	if result := httpinput.BindJSON(ctx, &input, 4096); result != nil {
		return result
	}
	if err := s.UpdateScope(ctx, roleID, scopeID, input.Permissions); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().NoContent()
}

func (s Service) detachHTTP(ctx web.Context) web.Response {
	roleID, roleOK := httpinput.ID(ctx, "id")
	scopeID, scopeOK := httpinput.ID(ctx, "scope_id")
	if !roleOK || !scopeOK {
		return ctx.Response().NoContent(http.StatusUnprocessableEntity)
	}
	if err := s.DetachScope(ctx, roleID, scopeID); err != nil {
		return respondError(ctx, err)
	}
	return ctx.Response().NoContent()
}
