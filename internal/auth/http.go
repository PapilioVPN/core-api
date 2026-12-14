package auth

import (
	"context"
	"errors"
	"net/http"
	"strings"

	"github.com/PapilioVPN/core-api/internal/httpapi"
	"github.com/PapilioVPN/core-api/internal/identity"
	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/contracts/route"
)

type loginBody struct {
	Username string `json:"username"`
	Password string `json:"password"`
}

type refreshBody struct {
	Token string `json:"refresh_token"`
}

func RegisterRoutes(router route.Router, s *Service, throttle web.Middleware) {
	router.Middleware(throttle).Post("/admin/auth/tokens", s.loginHTTP)
	router.Post("/admin/auth/refresh-tokens", s.refreshHTTP)
	router.Delete("/admin/auth/refresh-tokens", s.logoutHTTP)
	router.Middleware(Middleware{Service: s}).Get("/admin/account/me", meHTTP)
}

func (s *Service) loginHTTP(ctx web.Context) web.Response {
	var body loginBody
	if response := httpapi.Decode(ctx, &body); response != nil {
		return response
	}
	if _, ok := identity.Username(body.Username); !ok {
		return httpapi.Invalid(ctx, "username", "Use 3 to 64 letters, digits, dots, underscores or hyphens")
	}
	if len(body.Password) == 0 || len(body.Password) > 128 {
		return httpapi.Invalid(ctx, "password", "Enter a password of up to 128 bytes")
	}
	pair, err := s.Login(ctx.Request().Origin().Context(), body.Username, body.Password)
	if err != nil {
		return responseError(ctx, err)
	}
	return httpapi.Data(ctx, pair, nil)
}

func (s *Service) refreshHTTP(ctx web.Context) web.Response {
	var body refreshBody
	if response := httpapi.Decode(ctx, &body); response != nil {
		return response
	}
	pair, err := s.Refresh(ctx.Request().Origin().Context(), body.Token)
	if err != nil {
		return responseError(ctx, err)
	}
	return httpapi.Data(ctx, pair, nil)
}

func (s *Service) logoutHTTP(ctx web.Context) web.Response {
	var body refreshBody
	if response := httpapi.Decode(ctx, &body); response != nil {
		return response
	}
	if err := s.Logout(ctx.Request().Origin().Context(), body.Token); err != nil {
		return responseError(ctx, err)
	}
	return httpapi.Data(ctx, nil, nil)
}

type profileKey struct{}

type Middleware struct {
	Service *Service
}

func (Middleware) Signature() string { return "core:admin-session" }

func (m Middleware) Handle(ctx web.Context) {
	request := ctx.Request().Origin()
	fields := strings.Fields(request.Header.Get("Authorization"))
	if len(fields) != 2 || !strings.EqualFold(fields[0], "Bearer") {
		abort(ctx, identity.ErrUnauthenticated)
		return
	}
	profile, err := m.Service.Authenticate(request.Context(), fields[1])
	if err != nil {
		abort(ctx, err)
		return
	}
	actor := identity.Actor{
		UserID: profile.ID, SessionID: profile.sessionID,
		SuperAdmin: profile.IsSuperAdmin, Grants: profile.Scopes,
	}
	requestContext := identity.WithActor(request.Context(), actor)
	ctx.WithContext(context.WithValue(requestContext, profileKey{}, profile))
	ctx.Request().Next()
}

func meHTTP(ctx web.Context) web.Response {
	profile, ok := ctx.Value(profileKey{}).(Profile)
	if !ok {
		return responseError(ctx, ErrSessionUnavailable)
	}
	return httpapi.Data(ctx, profile, nil)
}

func responseError(ctx web.Context, err error) web.Response {
	switch {
	case errors.Is(err, ErrInvalidCredentials):
		return httpapi.Failure(ctx, http.StatusUnauthorized, "invalid_credentials")
	case errors.Is(err, ErrSessionUnavailable):
		ctx.Response().Header("WWW-Authenticate", "Bearer")
		return httpapi.Failure(ctx, http.StatusUnauthorized, "session_unavailable")
	case errors.Is(err, ErrRefreshUsed):
		return httpapi.Failure(ctx, http.StatusUnauthorized, "refresh_token_used")
	case errors.Is(err, ErrLoginBusy):
		ctx.Response().Header("Retry-After", "1")
		return httpapi.Failure(ctx, http.StatusServiceUnavailable, "login_busy")
	default:
		return httpapi.OperationError(ctx, err, nil, "")
	}
}

func abort(ctx web.Context, err error) {
	if response, ok := responseError(ctx, err).(web.AbortableResponse); ok {
		_ = response.Abort()
	}
}
