package bootstrap

import (
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/PapilioVPN/core-api/config"
	"github.com/PapilioVPN/core-api/internal/auth"
	"github.com/PapilioVPN/core-api/internal/roles"
	"github.com/PapilioVPN/core-api/internal/users"
	"github.com/goravel/framework/facades"
)

func TestAccessWrites(t *testing.T) {
	pool := operatorDatabase(t)
	app := newApplication(config.Development{Port: 8080, AppKey: "test-key-not-for-real-deployment"}, pool, nil)
	t.Cleanup(func() { app.Fresh() })
	router := app.MakeRoute()
	const password = "isolated-access-password"
	owner, err := users.CreateAdmin(t.Context(), pool, facades.Hash(), users.AdminInput{Username: "test-owner", Password: password})
	if err != nil {
		t.Fatal(err)
	}
	login := func(username, pass string, status int) auth.TokenPair {
		t.Helper()
		value := fmt.Sprintf(`{"username":%q,"password":%q}`, username, pass)
		return decode[struct{ Data auth.TokenPair }](t, send(t, router, http.MethodPost, "/admin/auth/tokens",
			"", value, status)).Data
	}
	admin := login("test-owner", password, http.StatusOK).AccessToken
	ownerPath := fmt.Sprintf("/admin/users/%d", owner.ID)
	send(t, router, http.MethodPatch, ownerPath, admin, `{"is_active":false}`, http.StatusConflict)
	send(t, router, http.MethodDelete, ownerPath, admin, "", http.StatusConflict)
	send(t, router, http.MethodDelete, fmt.Sprintf("/admin/roles/%d", owner.RoleID), admin, "", http.StatusForbidden)

	createRole := func(key string) roles.Role {
		t.Helper()
		value := fmt.Sprintf(`{"key":%q,"title":"Test role","description":"Original"}`, key)
		return decode[struct{ Data roles.Role }](t, send(t, router, http.MethodPost, "/admin/roles", admin, value, http.StatusCreated)).Data
	}
	limited := createRole("limited-operator")
	manager := createRole("grant-manager")
	rolePath := fmt.Sprintf("/admin/roles/%d", limited.ID)
	role := decode[struct{ Data roles.Role }](t, send(t, router, http.MethodPatch, rolePath, admin,
		`{"description":null,"is_active":false}`, http.StatusOK)).Data
	if role.Description != nil || role.IsActive {
		t.Fatalf("explicit null or false was lost: %+v", role)
	}
	userBody := func(username string, roleID int64) string {
		return fmt.Sprintf(`{"first_name":"Test","last_name":"Operator","username":%q,"email":"test@example.com","role_id":%d,"password":%q}`, username, roleID, password)
	}
	send(t, router, http.MethodPost, "/admin/users", admin, userBody("test-user", limited.ID), http.StatusConflict)
	send(t, router, http.MethodPatch, rolePath, admin, `{"is_active":true}`, http.StatusOK)
	operator := decode[struct{ Data users.User }](t, send(t, router, http.MethodPost, "/admin/users", admin,
		userBody("Test-User", limited.ID), http.StatusCreated)).Data
	if operator.Username != "test-user" || operator.IsSuperAdmin {
		t.Fatalf("incorrect user: %+v", operator)
	}
	operatorPath := fmt.Sprintf("/admin/users/%d", operator.ID)
	send(t, router, http.MethodPost, "/admin/users", admin, userBody("test-user", limited.ID), http.StatusConflict)
	send(t, router, http.MethodDelete, rolePath, admin, "", http.StatusConflict)
	get(t, router, "/admin/users?page=1&page=2", admin, http.StatusUnprocessableEntity)
	get(t, router, "/admin/users?per_page=101", admin, http.StatusUnprocessableEntity)
	get(t, router, "/admin/users?is_active=False", admin, http.StatusOK)
	token := login("test-user", password, http.StatusOK)
	get(t, router, "/admin/users", token.AccessToken, http.StatusForbidden)
	var accessID int64
	if err := pool.QueryRow(t.Context(), "INSERT INTO tbl_scopes (key,title) VALUES ('access','Access') RETURNING id").Scan(&accessID); err != nil {
		t.Fatal(err)
	}
	grantPath := fmt.Sprintf("/admin/roles/%d/scopes", manager.ID)
	send(t, router, http.MethodPost, grantPath, admin,
		fmt.Sprintf(`{"scope_id":%d,"permissions":15}`, accessID), http.StatusCreated)
	send(t, router, http.MethodPatch, operatorPath+"/role", admin, fmt.Sprintf(`{"role_id":%d}`, manager.ID), http.StatusOK)
	get(t, router, "/admin/users", token.AccessToken, http.StatusOK)
	send(t, router, http.MethodPatch, ownerPath, token.AccessToken, `{"first_name":"Denied"}`, http.StatusForbidden)
	send(t, router, http.MethodPatch, operatorPath+"/role", token.AccessToken,
		fmt.Sprintf(`{"role_id":%d}`, owner.RoleID), http.StatusForbidden)
	send(t, router, http.MethodPatch, fmt.Sprintf("/admin/scopes/%d", accessID), token.AccessToken,
		`{"is_active":false}`, http.StatusForbidden)

	changed := decode[struct{ Data users.User }](t, send(t, router, http.MethodPatch, operatorPath, admin,
		`{"email":null,"first_name":"  Updated  "}`, http.StatusOK)).Data
	if changed.Email != nil || changed.FirstName != "Updated" || changed.LastName != "Operator" {
		t.Fatalf("patch changed the wrong fields: %+v", changed)
	}

	const replacement = "isolated-replacement-password"
	changePassword := fmt.Sprintf(`{"current_password":%q,"password":%q}`, password, replacement)
	send(t, router, http.MethodPatch, ownerPath+"/password", token.AccessToken, changePassword, http.StatusForbidden)
	send(t, router, http.MethodPatch, "/admin/account/me/password", token.AccessToken,
		`{"current_password":"incorrect","password":"isolated-replacement-password"}`, http.StatusUnauthorized)
	send(t, router, http.MethodPatch, "/admin/account/me/password", token.AccessToken, changePassword, http.StatusOK)
	get(t, router, "/admin/account/me", token.AccessToken, http.StatusUnauthorized)
	send(t, router, http.MethodPost, "/admin/auth/refresh-tokens", "",
		fmt.Sprintf(`{"refresh_token":%q}`, token.RefreshToken), http.StatusUnauthorized)
	login("test-user", password, http.StatusUnauthorized)
	replacementToken := login("test-user", replacement, http.StatusOK).AccessToken
	send(t, router, http.MethodPatch, operatorPath, admin, `{"is_active":false}`, http.StatusOK)
	send(t, router, http.MethodPatch, operatorPath, admin, `{"is_active":true}`, http.StatusOK)
	get(t, router, "/admin/account/me", replacementToken, http.StatusUnauthorized)
	send(t, router, http.MethodDelete, operatorPath, admin, "", http.StatusOK)
	send(t, router, http.MethodDelete, rolePath, admin, "", http.StatusOK)

	backup, err := users.CreateAdmin(t.Context(), pool, facades.Hash(), users.AdminInput{Username: "test-backup", Password: password})
	if err != nil {
		t.Fatal(err)
	}
	backupPath := fmt.Sprintf("/admin/users/%d", backup.ID)
	start := make(chan struct{})
	statuses := make(chan int, 2)
	for _, target := range []string{ownerPath, backupPath} {
		go func() {
			<-start
			req := httptest.NewRequest(http.MethodPatch, target, strings.NewReader(`{"is_active":false}`))
			req.Header.Set("Authorization", "Bearer "+admin)
			req.Header.Set("Content-Type", "application/json")
			response := httptest.NewRecorder()
			router.ServeHTTP(response, req)
			statuses <- response.Code
		}()
	}
	close(start)
	first, second := <-statuses, <-statuses
	if first != http.StatusOK && second != http.StatusOK {
		t.Fatalf("both deactivations failed: %d and %d", first, second)
	}
	var active, passwordAudits int
	if err := pool.QueryRow(t.Context(), "SELECT count(*) FROM tbl_users WHERE is_active AND is_super_admin").Scan(&active); err != nil || active != 1 {
		t.Fatalf("active Super Admins = %d, want 1, error %v", active, err)
	}
	if err := pool.QueryRow(t.Context(),
		"SELECT count(*) FROM tbl_audit_events WHERE action = 'user.password.update' AND details = '{}'::jsonb").Scan(&passwordAudits); err != nil || passwordAudits != 1 {
		t.Fatalf("credential-free password audit count = %d, error %v", passwordAudits, err)
	}
}
