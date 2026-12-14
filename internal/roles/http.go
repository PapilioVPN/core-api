package roles

import (
	"github.com/PapilioVPN/core-api/internal/httpapi"
	"github.com/PapilioVPN/core-api/internal/identity"
	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/contracts/route"
)

func RegisterRoutes(router route.Router, service *Service) {
	router.Get("/roles", service.listHTTP)
	router.Middleware(createAssignments).Post("/roles", service.createHTTP)
	router.Middleware(updateAssignments).Patch("/roles/{role_id}", service.patchHTTP)
	router.Middleware(deleteAssignments).Delete("/roles/{role_id}", service.deleteHTTP)
	router.Get("/roles/{role_id}", service.getHTTP)
	registerAssignmentRoutes(router, service)
}

type listMeta struct {
	httpapi.PageMeta
	Filters []httpapi.Filter[bool] `json:"filters"`
}

func (s *Service) listHTTP(ctx web.Context) web.Response {
	query, response := httpapi.ReadListQuery(ctx, ctx.Request().Origin().URL.Query(), "title", nil)
	if response != nil {
		return response
	}
	result, err := s.List(ctx, identity.ActorFrom(ctx), Filter{Title: query.Text, IsActive: query.IsActive}, query.Page)
	if err != nil {
		return httpapi.OperationError(ctx, err, ErrNotFound, "role_not_found")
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
	id, ok := httpapi.PositiveID(ctx.Request().Route("role_id"))
	if !ok {
		return httpapi.Invalid(ctx, "id", "Role ID must be a positive integer")
	}
	role, err := s.Get(ctx, identity.ActorFrom(ctx), id)
	if err != nil {
		return httpapi.OperationError(ctx, err, ErrNotFound, "role_not_found")
	}
	return httpapi.Data(ctx, role, nil)
}
