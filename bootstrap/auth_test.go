package bootstrap

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/PapilioVPN/core-api/internal/auth"
	"github.com/PapilioVPN/core-api/internal/users"
	"github.com/goravel/framework/facades"
	"github.com/jackc/pgx/v5/pgxpool"
)

func testAdminSession(t *testing.T, pool *pgxpool.Pool, router http.Handler) {
	t.Helper()
	ctx := t.Context()
	admin, err := users.CreateAdmin(ctx, pool, facades.Hash(), users.AdminInput{
		Username: "Example.Owner", FirstName: "Example", LastName: "Owner", Password: "isolated-test-password",
	})
	if err != nil {
		t.Fatal(err)
	}
	var roleKey string
	err = pool.QueryRow(ctx, "SELECT key FROM tbl_roles WHERE id = $1", admin.RoleID).Scan(&roleKey)
	if err != nil || roleKey != "super-admin" || !admin.IsSuperAdmin || admin.Username != "example.owner" {
		t.Fatalf("admin provisioning: %+v, role %s, error %v", admin, roleKey, err)
	}

	const login = "/admin/auth/tokens"
	const refresh = "/admin/auth/refresh-tokens"
	const profile = "/admin/account/me"
	send(t, router, http.MethodPost, login, "", `{"username":"example.owner","password":"bad-password"}`, http.StatusUnauthorized)
	send(t, router, http.MethodPost, login, "", `{"mobile":"09120000000","password":"isolated-test-password"}`, http.StatusBadRequest)
	first := decode[struct{ Data auth.TokenPair }](t, send(t, router, http.MethodPost, login, "",
		`{"username":"Example.OWNER","password":"isolated-test-password"}`, http.StatusOK)).Data
	if first.AccessToken == "" || first.RefreshToken == "" || !first.AccessExpiresAt.Before(first.RefreshExpiresAt) {
		t.Fatalf("invalid token pair expirations")
	}
	me := decode[struct{ Data auth.Profile }](t, get(t, router, profile, first.AccessToken, http.StatusOK)).Data
	if me.ID != admin.ID || me.Username != admin.Username || !me.IsSuperAdmin {
		t.Fatalf("unexpected administrator profile: %+v", me)
	}

	old := `{"refresh_token":"` + first.RefreshToken + `"}`
	results := make(chan *httptest.ResponseRecorder, 2)
	start := make(chan struct{})
	for range 2 {
		go func() {
			<-start
			req := httptest.NewRequest(http.MethodPost, refresh, strings.NewReader(old))
			req.Header.Set("Content-Type", "application/json")
			response := httptest.NewRecorder()
			router.ServeHTTP(response, req)
			results <- response
		}()
	}
	close(start)

	var next auth.TokenPair
	successes, rejected := 0, 0
	for range 2 {
		response := <-results
		switch response.Code {
		case http.StatusOK:
			successes++
			next = decode[struct{ Data auth.TokenPair }](t, response.Body.Bytes()).Data
		case http.StatusUnauthorized:
			rejected++
		default:
			t.Fatalf("concurrent refresh returned %d", response.Code)
		}
	}
	if successes != 1 || rejected != 1 || next.RefreshToken == "" || next.RefreshToken == first.RefreshToken {
		t.Fatalf("refresh rotation successes = %d, rejections = %d", successes, rejected)
	}
	current := `{"refresh_token":"` + next.RefreshToken + `"}`
	send(t, router, http.MethodDelete, refresh, "", current, http.StatusOK)
	send(t, router, http.MethodDelete, refresh, "", current, http.StatusOK)
	get(t, router, profile, first.AccessToken, http.StatusUnauthorized)
	get(t, router, profile, next.AccessToken, http.StatusUnauthorized)
}
