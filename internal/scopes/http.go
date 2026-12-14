package scopes

import (
	"encoding/json"
	"errors"
	"regexp"
	"unicode/utf8"

	"github.com/PapilioVPN/core-api/internal/httpapi"
	"github.com/PapilioVPN/core-api/internal/identity"
	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/contracts/route"
)

var scopeKey = regexp.MustCompile(`^[a-z0-9-]{2,55}$`)

func RegisterRoutes(router route.Router, service *Service) {
	router.Get("/scopes", service.listHTTP)
	router.Get("/scopes/{id}", service.getHTTP)
	router.Post("/scopes", service.createHTTP)
	router.Patch("/scopes/{id}", service.updateHTTP)
	router.Delete("/scopes/{id}", service.deleteHTTP)
}

type listMeta struct {
	httpapi.PageMeta
	Filters []httpapi.Filter[bool] `json:"filters"`
}

func (s *Service) listHTTP(ctx web.Context) web.Response {
	query, response := httpapi.ReadListQuery(ctx, ctx.Request().Origin().URL.Query(), "title")
	if response != nil {
		return response
	}
	result, err := s.List(ctx, identity.ActorFrom(ctx), Filter{Title: query.Text, IsActive: query.IsActive}, query.Page)
	if err != nil {
		return scopeError(ctx, err)
	}
	var active, inactive int64
	for _, count := range result.ActiveCounts {
		if count.IsActive {
			active = count.Count
		} else {
			inactive = count.Count
		}
	}
	return httpapi.Data(ctx, result.Items, listMeta{
		PageMeta: httpapi.PageMeta{Metadata: result.Pager, Pager: result.Pager},
		Filters:  []httpapi.Filter[bool]{httpapi.ActiveFilter(active, inactive)},
	})
}

func (s *Service) getHTTP(ctx web.Context) web.Response {
	id, ok := httpapi.PositiveID(ctx.Request().Route("id"))
	if !ok {
		return httpapi.Invalid(ctx, "id", "Scope ID must be a positive integer")
	}
	scope, err := s.Get(ctx, identity.ActorFrom(ctx), id)
	if err != nil {
		return scopeError(ctx, err)
	}
	return httpapi.Data(ctx, scope, nil)
}

type createBody struct {
	Key         string          `json:"key"`
	Title       string          `json:"title"`
	Description *string         `json:"description"`
	IsActive    json.RawMessage `json:"is_active"`
}

func (s *Service) createHTTP(ctx web.Context) web.Response {
	var body *createBody
	if response := httpapi.Decode(ctx, &body); response != nil {
		return response
	}
	if body == nil || !scopeKey.MatchString(body.Key) {
		return httpapi.Invalid(ctx, "key", "Use 2 to 55 lowercase letters, digits or hyphens")
	}
	if !validTitle(body.Title) {
		return httpapi.Invalid(ctx, "title", "Title must be between 2 and 55 characters")
	}
	active := true
	if body.IsActive != nil {
		var value *bool
		if err := json.Unmarshal(body.IsActive, &value); err != nil || value == nil {
			return httpapi.Invalid(ctx, "is_active", "Active must be a boolean")
		}
		active = *value
	}
	scope, err := s.Create(ctx, identity.ActorFrom(ctx), CreateInput{
		Key: body.Key, Title: body.Title, Description: body.Description, IsActive: active,
	})
	if err != nil {
		return scopeError(ctx, err)
	}
	return httpapi.Created(ctx, scope)
}

type patchBody struct {
	Title       json.RawMessage `json:"title"`
	Description json.RawMessage `json:"description"`
	IsActive    json.RawMessage `json:"is_active"`
}

func (s *Service) updateHTTP(ctx web.Context) web.Response {
	id, ok := httpapi.PositiveID(ctx.Request().Route("id"))
	if !ok {
		return httpapi.Invalid(ctx, "id", "Scope ID must be a positive integer")
	}
	var body *patchBody
	if response := httpapi.Decode(ctx, &body); response != nil {
		return response
	}
	if body == nil {
		return scopeError(ctx, ErrEmptyEdit)
	}

	var input UpdateInput
	if body.Title != nil {
		if err := json.Unmarshal(body.Title, &input.Title); err != nil || input.Title == nil || !validTitle(*input.Title) {
			return httpapi.Invalid(ctx, "title", "Title must be between 2 and 55 characters")
		}
	}
	if body.Description != nil {
		input.SetDescription = true
		if err := json.Unmarshal(body.Description, &input.Description); err != nil {
			return httpapi.Invalid(ctx, "description", "Description must be a string or null")
		}
	}
	if body.IsActive != nil {
		if err := json.Unmarshal(body.IsActive, &input.IsActive); err != nil || input.IsActive == nil {
			return httpapi.Invalid(ctx, "is_active", "Active must be a boolean")
		}
	}
	scope, err := s.Update(ctx, identity.ActorFrom(ctx), id, input)
	if err != nil {
		return scopeError(ctx, err)
	}
	return httpapi.Data(ctx, scope, nil)
}

func (s *Service) deleteHTTP(ctx web.Context) web.Response {
	id, ok := httpapi.PositiveID(ctx.Request().Route("id"))
	if !ok {
		return httpapi.Invalid(ctx, "id", "Scope ID must be a positive integer")
	}
	scope, err := s.Delete(ctx, identity.ActorFrom(ctx), id)
	if err != nil {
		return scopeError(ctx, err)
	}
	return httpapi.Data(ctx, scope, nil)
}

func validTitle(title string) bool {
	length := utf8.RuneCountInString(title)
	return length >= 2 && length <= 55
}

func scopeError(ctx web.Context, err error) web.Response {
	switch {
	case errors.Is(err, ErrKeyInUse):
		return httpapi.Conflict(ctx, "scope_key_in_use")
	case errors.Is(err, ErrAssigned):
		return httpapi.Conflict(ctx, "scope_assigned")
	case errors.Is(err, ErrEmptyEdit):
		return httpapi.Invalid(ctx, "body", "Supply at least one field to update")
	default:
		return httpapi.OperationError(ctx, err, ErrNotFound, "scope_not_found")
	}
}
