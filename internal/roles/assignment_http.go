package roles

import (
	"context"
	"errors"
	"net/http"
	"slices"
	"strconv"
	"strings"

	"github.com/PapilioVPN/core-api/internal/httpapi"
	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/PapilioVPN/core-api/internal/scopes"
	gateaccess "github.com/goravel/framework/auth/access"
	"github.com/goravel/framework/contracts/auth/access"
	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/contracts/route"
	"github.com/goravel/framework/facades"
)

const assignmentPath = "/roles/{role_id}/scopes"

type assignmentGate struct {
	name string
	op   identity.Permission
}

var (
	readAssignments   = assignmentGate{"role-scopes.read", identity.Read}
	createAssignments = assignmentGate{"role-scopes.create", identity.Create}
	updateAssignments = assignmentGate{"role-scopes.update", identity.Update}
	deleteAssignments = assignmentGate{"role-scopes.delete", identity.Delete}
)

func RegisterAssignmentGates(gate access.Gate) {
	for _, ability := range [...]assignmentGate{readAssignments, createAssignments, updateAssignments, deleteAssignments} {
		gate.Define(ability.name, func(ctx context.Context, _ map[string]any) access.Response {
			if err := identity.ActorFrom(ctx).RequireAccess(ability.op); err != nil {
				return gateaccess.NewDenyResponse(err.Error())
			}
			return gateaccess.NewAllowResponse()
		})
	}
}

func (g assignmentGate) Signature() string { return g.name }

func (g assignmentGate) Handle(ctx web.Context) {
	if facades.Gate().WithContext(ctx.Context()).Allows(g.name, nil) {
		ctx.Request().Next()
		return
	}
	err := identity.ErrForbidden
	if identity.ActorFrom(ctx).UserID < 1 {
		err = identity.ErrUnauthenticated
	}
	if response, ok := assignmentError(ctx, err).(web.AbortableResponse); ok {
		_ = response.Abort()
	}
}

func registerAssignmentRoutes(router route.Router, s *Service) {
	router.Middleware(readAssignments).Get(assignmentPath, s.listAssignmentsHTTP)
	router.Middleware(createAssignments).Post(assignmentPath, s.changeAssignmentHTTP(identity.Create))
	router.Middleware(updateAssignments).Patch(assignmentPath, s.changeAssignmentHTTP(identity.Update))
	router.Middleware(deleteAssignments).Delete(assignmentPath, s.deleteAssignmentHTTP)
	router.Middleware(createAssignments).Post(assignmentPath+"/batch", s.batchAssignmentsHTTP(identity.Create))
	router.Middleware(updateAssignments).Patch(assignmentPath+"/batch", s.batchAssignmentsHTTP(identity.Update))
}

type assignmentMeta struct {
	httpapi.PageMeta
	Filters []httpapi.Filter[int64] `json:"filters"`
	Scopes  []scopes.Scope          `json:"scopes"`
}

func (s *Service) listAssignmentsHTTP(ctx web.Context) web.Response {
	roleID, ok := httpapi.PositiveID(ctx.Request().Route("role_id"))
	if !ok {
		return httpapi.Invalid(ctx, "role_id", "Role ID must be a positive integer")
	}
	params := ctx.Request().Origin().URL.Query()
	page, response := httpapi.ReadPage(ctx, params)
	if response != nil {
		return response
	}
	var scopeID *int64
	if params.Has("scope_id") {
		value, ok := httpapi.PositiveID(params.Get("scope_id"))
		if !ok {
			return httpapi.Invalid(ctx, "scope_id", "Scope ID must be a positive integer")
		}
		scopeID = &value
	}
	result, err := s.ListAssignments(ctx.Request().Origin().Context(), identity.ActorFrom(ctx), roleID, scopeID, page)
	if err != nil {
		return assignmentError(ctx, err)
	}

	options := make([]httpapi.FilterOption[int64], 0, len(result.Options))
	for _, scope := range result.Options {
		options = append(options, httpapi.FilterOption[int64]{ID: scope.ID, Label: scope.Title, Count: 1})
	}
	return httpapi.Data(ctx, result.Items, assignmentMeta{
		PageMeta: httpapi.PageMeta{Metadata: result.Pager, Pager: result.Pager},
		Filters:  []httpapi.Filter[int64]{{Key: "scope_id", Title: "Scope", Type: "radio", Options: options}},
		Scopes:   result.Scopes,
	})
}

type assignmentBody struct {
	ScopeID     *int64 `json:"scope_id"`
	Permissions *int16 `json:"permissions"`
}

type assignmentBatchBody struct {
	Items []assignmentBody `json:"items"`
}

const (
	scopeIDRule = "required|integer|min:1"
	maskRule    = "required|integer|min:0|max:15"
)

func (b assignmentBody) validationData() map[string]any {
	values := make(map[string]any, 2)
	if b.ScopeID != nil {
		values["scope_id"] = *b.ScopeID
	}
	if b.Permissions != nil {
		values["permissions"] = *b.Permissions
	}
	return values
}

func (b assignmentBody) input() AssignmentInput {
	return AssignmentInput{ScopeID: *b.ScopeID, Permissions: *b.Permissions}
}

func (s *Service) changeAssignmentHTTP(op identity.Permission) web.HandlerFunc {
	return func(ctx web.Context) web.Response {
		roleID, ok := httpapi.PositiveID(ctx.Request().Route("role_id"))
		if !ok {
			return httpapi.Invalid(ctx, "role_id", "Role ID must be a positive integer")
		}
		var body assignmentBody
		if response := httpapi.Decode(ctx, &body); response != nil {
			return response
		}
		if response := validateAssignments(ctx, body.validationData(), map[string]any{"scope_id": scopeIDRule, "permissions": maskRule}); response != nil {
			return response
		}

		item, err := s.ChangeAssignment(ctx.Request().Origin().Context(), identity.ActorFrom(ctx), roleID, op, body.input())
		if err != nil {
			return assignmentError(ctx, err)
		}
		if op == identity.Create {
			return httpapi.Created(ctx, item)
		}
		return httpapi.Data(ctx, item, nil)
	}
}

func (s *Service) deleteAssignmentHTTP(ctx web.Context) web.Response {
	roleID, ok := httpapi.PositiveID(ctx.Request().Route("role_id"))
	if !ok {
		return httpapi.Invalid(ctx, "role_id", "Role ID must be a positive integer")
	}
	var body struct {
		ScopeID *int64 `json:"scope_id"`
	}
	if response := httpapi.Decode(ctx, &body); response != nil {
		return response
	}
	data := assignmentBody{ScopeID: body.ScopeID}.validationData()
	if response := validateAssignments(ctx, data, map[string]any{"scope_id": scopeIDRule}); response != nil {
		return response
	}
	item, err := s.ChangeAssignment(ctx.Request().Origin().Context(), identity.ActorFrom(ctx), roleID, identity.Delete,
		AssignmentInput{ScopeID: *body.ScopeID})
	if err != nil {
		return assignmentError(ctx, err)
	}
	return httpapi.Data(ctx, item, nil)
}

func (s *Service) batchAssignmentsHTTP(op identity.Permission) web.HandlerFunc {
	return func(ctx web.Context) web.Response {
		roleID, ok := httpapi.PositiveID(ctx.Request().Route("role_id"))
		if !ok {
			return httpapi.Invalid(ctx, "role_id", "Role ID must be a positive integer")
		}
		var body assignmentBatchBody
		if response := httpapi.Decode(ctx, &body); response != nil {
			return response
		}
		values := make([]map[string]any, 0, len(body.Items))
		for _, item := range body.Items {
			values = append(values, item.validationData())
		}
		if response := validateAssignments(ctx, map[string]any{"items": values}, map[string]any{
			"items": "bail|required|array|min:1|max:100", "items.*.scope_id": scopeIDRule, "items.*.permissions": maskRule,
		}); response != nil {
			return response
		}
		input := make([]AssignmentInput, 0, len(body.Items))
		for _, item := range body.Items {
			input = append(input, item.input())
		}

		result, err := s.ChangeAssignments(ctx.Request().Origin().Context(), identity.ActorFrom(ctx), roleID, op, input)
		if err != nil {
			return assignmentError(ctx, err)
		}
		issues := make([]httpapi.Issue, 0, len(result.Issues))
		for _, issue := range result.Issues {
			_, code, field := assignmentStatus(issue.Err)
			issues = append(issues, httpapi.Issue{
				Code: code, Message: issue.Err.Error(), Location: []any{"items", issue.Index, field},
			})
		}
		return httpapi.Batch(ctx, result.Items, len(result.Items) > 0, issues)
	}
}

func validateAssignments(ctx web.Context, values map[string]any, rules map[string]any) web.Response {
	validator, err := facades.Validation().Make(ctx, values, rules)
	if err != nil {
		return httpapi.OperationError(ctx, err, nil, "")
	}
	if !validator.Fails() {
		return nil
	}
	all := validator.Errors().All()
	fields := make([]string, 0, len(all))
	for field := range all {
		fields = append(fields, field)
	}
	slices.Sort(fields)
	issues := make([]httpapi.Issue, 0, len(fields))
	for _, field := range fields {
		parts := strings.Split(field, ".")
		loc := make([]any, 0, len(parts))
		for _, part := range parts {
			index, err := strconv.Atoi(part)
			if err == nil {
				loc = append(loc, index)
			} else {
				loc = append(loc, part)
			}
		}
		issues = append(issues, httpapi.Issue{Code: "invalid_value", Message: validator.Errors().One(field), Location: loc})
	}
	return httpapi.Batch(ctx, nil, false, issues)
}

func assignmentStatus(err error) (int, string, string) {
	switch {
	case errors.Is(err, ErrScopeNotFound):
		return http.StatusNotFound, "scope_not_found", "scope_id"
	case errors.Is(err, ErrAssignmentNotFound):
		return http.StatusNotFound, "role_scope_not_found", "scope_id"
	case errors.Is(err, ErrAlreadyAssigned):
		return http.StatusConflict, "scope_already_assigned", "scope_id"
	case errors.Is(err, ErrDuplicateScope):
		return http.StatusUnprocessableEntity, "duplicate_scope", "scope_id"
	case errors.Is(err, ErrDelegationDenied):
		return http.StatusForbidden, "scope_delegation_denied", "permissions"
	default:
		return 0, "", ""
	}
}

func assignmentError(ctx web.Context, err error) web.Response {
	if status, code, _ := assignmentStatus(err); status != 0 {
		return httpapi.Failure(ctx, status, code)
	}
	if errors.Is(err, ErrInvalidAssignment) || errors.Is(err, ErrAssignmentBatch) {
		return httpapi.Invalid(ctx, "body", err.Error())
	}
	return httpapi.OperationError(ctx, err, ErrNotFound, "role_not_found")
}
