package users

import (
	"strconv"
	"strings"

	"github.com/PapilioVPN/core-api/internal/httpapi"
	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/PapilioVPN/core-api/internal/roles"
	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/contracts/route"
	"github.com/goravel/framework/http/middleware"
)

func RegisterRoutes(router route.Router, service *Service) {
	router.Get("/users", service.listHTTP)
	router.Get("/users/{id}", service.getHTTP)
	router.Post("/users", service.createHTTP)
	router.Patch("/users/{id}", service.patchHTTP)
	router.Delete("/users/{id}", service.deleteHTTP)
	router.Patch("/users/{id}/role", service.setRoleHTTP)
	password := router.Middleware(middleware.Throttle("admin-password"))
	password.Patch("/users/{id}/password", service.passwordHTTP)
	password.Patch("/account/me/password", service.passwordHTTP)
}

type listMeta struct {
	httpapi.PageMeta
	Filters []any        `json:"filters"`
	Roles   []roles.Role `json:"roles"`
}

func (s *Service) listHTTP(ctx web.Context) web.Response {
	params := ctx.Request().Origin().URL.Query()
	query, response := httpapi.ReadListQuery(ctx, params, "q", map[string]any{"role_id": "sometimes|required|integer|min:1"})
	if response != nil {
		return response
	}
	filter := Filter{Query: query.Text, IsActive: query.IsActive}
	if params.Has("role_id") {
		roleID, _ := strconv.ParseInt(strings.TrimSpace(ctx.Request().Query("role_id")), 10, 64)
		filter.RoleID = &roleID
	}

	result, err := s.List(ctx, identity.ActorFrom(ctx), filter, query.Page)
	if err != nil {
		return httpapi.OperationError(ctx, err, ErrNotFound, "user_not_found")
	}
	var active, inactive int64
	for _, count := range result.ActiveCounts {
		if count.IsActive {
			active = count.Count
		} else {
			inactive = count.Count
		}
	}
	options := make([]httpapi.FilterOption[int64], 0, len(result.RoleOptions))
	for _, role := range result.RoleOptions {
		options = append(options, httpapi.FilterOption[int64]{ID: role.ID, Label: role.Title, Count: role.Count})
	}
	roleFilter := httpapi.Filter[int64]{Key: "role_id", Title: "Role", Type: "radio", Options: options}
	return httpapi.Data(ctx, result.Items, listMeta{
		PageMeta: httpapi.PageMeta{Metadata: result.Pager, Pager: result.Pager},
		Filters:  []any{roleFilter, httpapi.ActiveFilter(active, inactive)},
		Roles:    result.Roles,
	})
}

func (s *Service) getHTTP(ctx web.Context) web.Response {
	id, ok := httpapi.PositiveID(ctx.Request().Route("id"))
	if !ok {
		return httpapi.Invalid(ctx, "id", "User ID must be a positive integer")
	}
	user, err := s.Get(ctx, identity.ActorFrom(ctx), id)
	if err != nil {
		return httpapi.OperationError(ctx, err, ErrNotFound, "user_not_found")
	}
	return httpapi.Data(ctx, user, nil)
}
