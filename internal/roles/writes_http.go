package roles

import (
	"encoding/json"
	"errors"
	"net/http"
	"strings"

	"github.com/PapilioVPN/core-api/internal/httpapi"
	"github.com/PapilioVPN/core-api/internal/identity"
	web "github.com/goravel/framework/contracts/http"
)

func (s *Service) createHTTP(ctx web.Context) web.Response {
	body := struct {
		Key         string  `json:"key"`
		Title       string  `json:"title"`
		Description *string `json:"description"`
		IsActive    bool    `json:"is_active"`
	}{IsActive: true}
	if response := httpapi.Decode(ctx, &body); response != nil {
		return response
	}
	body.Title = strings.TrimSpace(body.Title)
	if response := httpapi.ValidateFields(ctx, body, map[string]any{
		"key": "required|string|regex:^[a-z0-9-]{2,55}$", "title": "required|string|min:2|max:55",
	}); response != nil {
		return response
	}
	role, err := s.Create(ctx, identity.ActorFrom(ctx), CreateInput{
		Key: body.Key, Title: body.Title, Description: body.Description, IsActive: body.IsActive,
	})
	if err != nil {
		return roleWriteError(ctx, err)
	}
	return httpapi.Created(ctx, role)
}

func (s *Service) patchHTTP(ctx web.Context) web.Response {
	id, ok := httpapi.PositiveID(ctx.Request().Route("role_id"))
	if !ok {
		return httpapi.Invalid(ctx, "role_id", "Role ID must be a positive integer")
	}
	var body struct {
		Title       *string         `json:"title"`
		Description json.RawMessage `json:"description"`
		IsActive    *bool           `json:"is_active"`
	}
	if response := httpapi.Decode(ctx, &body); response != nil {
		return response
	}
	if body.Title != nil {
		*body.Title = strings.TrimSpace(*body.Title)
	}
	if response := httpapi.ValidateFields(ctx, body, map[string]any{
		"title": "nullable|string|min:2|max:55",
	}); response != nil {
		return response
	}
	patch := patchInput{Title: body.Title, IsActive: body.IsActive, SetDescription: body.Description != nil}
	if patch.SetDescription {
		if err := json.Unmarshal(body.Description, &patch.Description); err != nil {
			return httpapi.Invalid(ctx, "description", "Description must be a string or null")
		}
	}
	role, err := s.Patch(ctx, identity.ActorFrom(ctx), id, patch)
	if err != nil {
		return roleWriteError(ctx, err)
	}
	return httpapi.Data(ctx, role, nil)
}

func (s *Service) deleteHTTP(ctx web.Context) web.Response {
	id, ok := httpapi.PositiveID(ctx.Request().Route("role_id"))
	if !ok {
		return httpapi.Invalid(ctx, "role_id", "Role ID must be a positive integer")
	}
	role, err := s.Delete(ctx, identity.ActorFrom(ctx), id)
	if err != nil {
		return roleWriteError(ctx, err)
	}
	return httpapi.Data(ctx, role, nil)
}

func roleWriteError(ctx web.Context, err error) web.Response {
	switch {
	case errors.Is(err, errRolePatch):
		return httpapi.Invalid(ctx, "body", err.Error())
	case errors.Is(err, errRoleExists):
		return httpapi.Conflict(ctx, "role_key_in_use")
	case errors.Is(err, errRoleInUse):
		return httpapi.Conflict(ctx, "role_in_use")
	case errors.Is(err, errPrimaryRole):
		return httpapi.Failure(ctx, http.StatusForbidden, "protected_role")
	default:
		return httpapi.OperationError(ctx, err, ErrNotFound, "role_not_found")
	}
}
