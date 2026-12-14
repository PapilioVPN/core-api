package httpapi

import (
	"errors"
	"log/slog"
	"net/http"

	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/PapilioVPN/core-api/internal/paging"
	web "github.com/goravel/framework/contracts/http"
	"github.com/jackc/pgx/v5/pgconn"
)

type Envelope struct {
	Success bool `json:"success"`
	Data    any  `json:"data,omitempty"`
	Meta    any  `json:"meta,omitempty"`
}

type PageMeta struct {
	paging.Metadata
	Pager paging.Metadata `json:"pager"`
}

type Filter[T bool | int64] struct {
	Key     string            `json:"key"`
	Title   string            `json:"title"`
	Type    string            `json:"type"`
	Options []FilterOption[T] `json:"options"`
}

type FilterOption[T bool | int64] struct {
	ID    T      `json:"id"`
	Label string `json:"label"`
	Count int64  `json:"count"`
}

type errorDetail struct {
	Code    string `json:"message_code"`
	Message string `json:"message,omitempty"`
	Field   string `json:"field,omitempty"`
}

type errorEnvelope struct {
	Success bool          `json:"success"`
	Error   *errorDetail  `json:"error,omitempty"`
	Errors  []errorDetail `json:"errors,omitempty"`
}

func Data(ctx web.Context, data any, meta any) web.Response {
	ctx.Response().Header("Cache-Control", "no-store")
	return ctx.Response().Success().Json(Envelope{Success: true, Data: data, Meta: meta})
}

func Created(ctx web.Context, data any) web.Response {
	ctx.Response().Header("Cache-Control", "no-store")
	return ctx.Response().Status(http.StatusCreated).Json(Envelope{Success: true, Data: data})
}

func Conflict(ctx web.Context, code string) web.Response {
	return Failure(ctx, http.StatusConflict, code)
}

func Invalid(ctx web.Context, field, message string) web.Response {
	return ctx.Response().Json(http.StatusUnprocessableEntity, errorEnvelope{
		Errors: []errorDetail{{Code: "invalid_value", Field: field, Message: message}},
	})
}

func OperationError(ctx web.Context, err, notFound error, missingCode string) web.Response {
	var databaseError *pgconn.PgError
	switch {
	case errors.Is(err, identity.ErrUnauthenticated):
		ctx.Response().Header("WWW-Authenticate", "Bearer")
		return Failure(ctx, http.StatusUnauthorized, "authentication_required")
	case errors.Is(err, identity.ErrForbidden):
		return Failure(ctx, http.StatusForbidden, "access_denied")
	case errors.As(err, &databaseError) && (databaseError.Code == "40001" || databaseError.Code == "40P01"):
		return Conflict(ctx, "access_changed")
	case errors.Is(err, paging.ErrInvalid):
		return Invalid(ctx, "page", "Invalid pagination")
	case errors.Is(err, notFound):
		return Failure(ctx, http.StatusNotFound, missingCode)
	default:
		slog.ErrorContext(ctx, "Core API operation failed", "path", ctx.Request().Origin().URL.Path, "error", err)
		return Failure(ctx, http.StatusInternalServerError, "internal_error")
	}
}

func Failure(ctx web.Context, status int, code string) web.AbortableResponse {
	return ctx.Response().Json(status, errorEnvelope{Error: &errorDetail{Code: code}})
}

func ActiveFilter(active, inactive int64) Filter[bool] {
	return Filter[bool]{
		Key: "is_active", Title: "Status", Type: "radio",
		Options: []FilterOption[bool]{
			{ID: true, Label: "Active", Count: active},
			{ID: false, Label: "Inactive", Count: inactive},
		},
	}
}

// Issue identifies one invalid field or rejected batch item.
type Issue struct {
	Code     string `json:"message_code"`
	Message  string `json:"message"`
	Location []any  `json:"loc"`
}

func Batch(ctx web.Context, data any, success bool, issues []Issue) web.Response {
	status := http.StatusOK
	if !success {
		status = http.StatusUnprocessableEntity
		data = nil
	}
	ctx.Response().Header("Cache-Control", "no-store")
	return ctx.Response().Json(status, struct {
		Success bool    `json:"success"`
		Data    any     `json:"data,omitempty"`
		Errors  []Issue `json:"errors,omitempty"`
	}{success, data, issues})
}
