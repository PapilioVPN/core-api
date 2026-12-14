package users

import (
	"encoding/json"
	"errors"
	"net/http"
	"strings"

	"github.com/PapilioVPN/core-api/internal/httpapi"
	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/PapilioVPN/core-api/internal/roles"
	web "github.com/goravel/framework/contracts/http"
)

const usernameRule = "string|regex:" + identity.UsernamePattern

func (s *Service) createHTTP(ctx web.Context) web.Response {
	body := struct {
		FirstName string  `json:"first_name"`
		LastName  string  `json:"last_name"`
		Username  string  `json:"username"`
		Email     *string `json:"email"`
		RoleID    int64   `json:"role_id"`
		IsActive  bool    `json:"is_active"`
		Password  *string `json:"password"`
	}{IsActive: true}
	if response := httpapi.Decode(ctx, &body); response != nil {
		return response
	}
	body.FirstName = strings.TrimSpace(body.FirstName)
	body.LastName = strings.TrimSpace(body.LastName)
	body.Username, _ = identity.Username(body.Username)
	if response := httpapi.ValidateFields(ctx, body, map[string]any{
		"first_name": "required|string|min:2|max:55",
		"last_name":  "required|string|min:2|max:55",
		"username":   "required|" + usernameRule,
		"email":      "nullable|string|email|max:100",
		"role_id":    "integer|min:1",
		"password":   "nullable|string|min:8|max:128",
	}); response != nil {
		return response
	}
	user, err := s.create(ctx, identity.ActorFrom(ctx), CreateInput{
		FirstName: body.FirstName, LastName: body.LastName, Username: body.Username,
		Email: body.Email, RoleID: body.RoleID, IsActive: body.IsActive,
	}, body.Password)
	if err != nil {
		return writeResponseError(ctx, err)
	}
	return httpapi.Created(ctx, user)
}

func (s *Service) patchHTTP(ctx web.Context) web.Response {
	id, ok := httpapi.PositiveID(ctx.Request().Route("id"))
	if !ok {
		return httpapi.Invalid(ctx, "id", "User ID must be a positive integer")
	}
	var body struct {
		FirstName *string         `json:"first_name"`
		LastName  *string         `json:"last_name"`
		Username  *string         `json:"username"`
		Email     json.RawMessage `json:"email"`
		IsActive  *bool           `json:"is_active"`
	}
	if response := httpapi.Decode(ctx, &body); response != nil {
		return response
	}
	if body.FirstName != nil {
		*body.FirstName = strings.TrimSpace(*body.FirstName)
	}
	if body.LastName != nil {
		*body.LastName = strings.TrimSpace(*body.LastName)
	}
	if body.Username != nil {
		*body.Username, _ = identity.Username(*body.Username)
	}
	patch := patchInput{
		FirstName: body.FirstName, LastName: body.LastName, Username: body.Username,
		SetEmail: body.Email != nil, IsActive: body.IsActive,
	}
	if patch.SetEmail {
		if err := json.Unmarshal(body.Email, &patch.Email); err != nil {
			return httpapi.Invalid(ctx, "email", "Email must be a string or null")
		}
	}
	if response := httpapi.ValidateFields(ctx, patch, map[string]any{
		"first_name": "nullable|string|min:2|max:55", "last_name": "nullable|string|min:2|max:55",
		"username": "nullable|" + usernameRule, "email": "nullable|string|email|max:100",
	}); response != nil {
		return response
	}
	user, err := s.patch(ctx, identity.ActorFrom(ctx), id, patch)
	if err != nil {
		return writeResponseError(ctx, err)
	}
	return httpapi.Data(ctx, user, nil)
}

func (s *Service) setRoleHTTP(ctx web.Context) web.Response {
	id, ok := httpapi.PositiveID(ctx.Request().Route("id"))
	if !ok {
		return httpapi.Invalid(ctx, "id", "User ID must be a positive integer")
	}
	var body struct {
		RoleID int64 `json:"role_id"`
	}
	if response := httpapi.Decode(ctx, &body); response != nil {
		return response
	}
	if response := httpapi.ValidateFields(ctx, body, map[string]any{"role_id": "integer|min:1"}); response != nil {
		return response
	}
	user, err := s.setRole(ctx, identity.ActorFrom(ctx), id, body.RoleID)
	if err != nil {
		return writeResponseError(ctx, err)
	}
	return httpapi.Data(ctx, user, nil)
}

func (s *Service) deleteHTTP(ctx web.Context) web.Response {
	id, ok := httpapi.PositiveID(ctx.Request().Route("id"))
	if !ok {
		return httpapi.Invalid(ctx, "id", "User ID must be a positive integer")
	}
	user, err := s.delete(ctx, identity.ActorFrom(ctx), id)
	if err != nil {
		return writeResponseError(ctx, err)
	}
	return httpapi.Data(ctx, user, nil)
}

func (s *Service) passwordHTTP(ctx web.Context) web.Response {
	actor := identity.ActorFrom(ctx)
	if raw := ctx.Request().Route("id"); raw != "" {
		id, ok := httpapi.PositiveID(raw)
		if !ok {
			return httpapi.Invalid(ctx, "id", "User ID must be a positive integer")
		}
		if actor.UserID != id {
			return writeResponseError(ctx, identity.ErrForbidden)
		}
		if err := actor.RequireAccess(identity.Update); err != nil {
			return writeResponseError(ctx, err)
		}
	}
	var body struct {
		CurrentPassword string `json:"current_password"`
		Password        string `json:"password"`
	}
	if response := httpapi.Decode(ctx, &body); response != nil {
		return response
	}
	if response := httpapi.ValidateFields(ctx, body, map[string]any{
		"current_password": "required|string|max:128", "password": "required|string|min:8|max:128",
	}); response != nil {
		return response
	}
	user, err := s.changePassword(ctx, actor, body.CurrentPassword, body.Password)
	if err != nil {
		return writeResponseError(ctx, err)
	}
	return httpapi.Data(ctx, user, nil)
}

func writeResponseError(ctx web.Context, err error) web.Response {
	switch {
	case errors.Is(err, errEmptyPatch):
		return httpapi.Invalid(ctx, "body", err.Error())
	case errors.Is(err, errPasswordLength):
		return httpapi.Invalid(ctx, "password", err.Error())
	case errors.Is(err, errUsernameInUse):
		return httpapi.Conflict(ctx, "username_in_use")
	case errors.Is(err, errInactiveRole):
		return httpapi.Conflict(ctx, "role_inactive")
	case errors.Is(err, errPasswordChanged):
		return httpapi.Conflict(ctx, "password_changed")
	case errors.Is(err, errLastSuperAdmin):
		return httpapi.Conflict(ctx, "last_super_admin")
	case errors.Is(err, errCurrentPassword):
		return httpapi.Failure(ctx, http.StatusUnauthorized, "invalid_current_password")
	case errors.Is(err, roles.ErrNotFound):
		return httpapi.OperationError(ctx, err, roles.ErrNotFound, "role_not_found")
	default:
		return httpapi.OperationError(ctx, err, ErrNotFound, "user_not_found")
	}
}
