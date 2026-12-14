package bootstrap

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/PapilioVPN/core-api/config"
)

func TestLoginThrottle(t *testing.T) {
	pool := operatorDatabase(t)
	app := newApplication(config.Development{Port: 8080, AppKey: "test-key-not-for-real-deployment"}, pool, nil)
	t.Cleanup(func() { app.Fresh() })
	router := app.MakeRoute()
	attempt := func(address string, expected int) {
		t.Helper()
		request := httptest.NewRequest(http.MethodPost, "/admin/auth/tokens", strings.NewReader(`{}`))
		request.RemoteAddr = address
		request.Header.Set("Content-Type", "application/json")
		reply := httptest.NewRecorder()
		router.ServeHTTP(reply, request)
		if reply.Code != expected {
			t.Fatalf("login from %s returned %d, want %d", address, reply.Code, expected)
		}
		if expected == http.StatusTooManyRequests &&
			(reply.Header().Get("Retry-After") == "" || !strings.Contains(reply.Body.String(), "rate_limited")) {
			t.Fatalf("missing rate limit headers or error: %v %s", reply.Header(), reply.Body)
		}
	}

	for range 10 {
		attempt("192.0.2.1:1234", http.StatusUnprocessableEntity)
	}
	attempt("192.0.2.1:5678", http.StatusTooManyRequests)
	attempt("192.0.2.2:1234", http.StatusUnprocessableEntity)
}
