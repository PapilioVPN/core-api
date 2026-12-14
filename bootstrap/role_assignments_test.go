package bootstrap

import (
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/PapilioVPN/core-api/config"
	"github.com/PapilioVPN/core-api/internal/auth"
	"github.com/PapilioVPN/core-api/internal/httpapi"
	"github.com/PapilioVPN/core-api/internal/paging"
	"github.com/PapilioVPN/core-api/internal/roles"
	"github.com/PapilioVPN/core-api/internal/scopes"
	"github.com/PapilioVPN/core-api/internal/users"
	"github.com/goravel/framework/facades"
)

func TestRoleAssignments(t *testing.T) {
	pool := operatorDatabase(t)
	ctx := t.Context()
	app := newApplication(config.Development{Port: 8080, AppKey: "test-key-not-for-real-deployment"}, pool, nil)
	t.Cleanup(func() { app.Fresh() })
	router := app.MakeRoute()
	hasher := facades.Hash()
	const password = "isolated-grant-password"
	if _, err := users.CreateAdmin(ctx, pool, hasher, users.AdminInput{Username: "test-owner", Password: password}); err != nil {
		t.Fatal(err)
	}
	roleRepo := roles.NewRepository(pool)
	scopeRepo := scopes.NewRepository(pool)
	managerRole, err := roleRepo.Create(ctx, roles.CreateInput{Key: "manager", Title: "Grant manager", IsActive: true})
	if err != nil {
		t.Fatal(err)
	}
	targetRole, err := roleRepo.Create(ctx, roles.CreateInput{Key: "delegated", Title: "Delegated operator", IsActive: true})
	if err != nil {
		t.Fatal(err)
	}
	digest, err := hasher.Make(password)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := users.NewRepository(pool).Create(ctx, users.CreateInput{
		Username: "test-manager", FirstName: "Grant manager", RoleID: managerRole.ID, IsActive: true, PasswordHash: &digest,
	}); err != nil {
		t.Fatal(err)
	}
	scopeIDs := make(map[string]int64)
	for _, key := range []string{"access", "network", "storage", "audit"} {
		scope, err := scopeRepo.Create(ctx, scopes.CreateInput{Key: key, Title: key, IsActive: true})
		if err != nil {
			t.Fatal(err)
		}
		scopeIDs[key] = scope.ID
	}
	if _, err := pool.Exec(ctx, "INSERT INTO tbl_role_scopes (role_id, scope_id, permissions) VALUES ($1,$2,15),($1,$3,5),($1,$4,1)",
		managerRole.ID, scopeIDs["access"], scopeIDs["network"], scopeIDs["storage"]); err != nil {
		t.Fatal(err)
	}

	login := func(username string) string {
		t.Helper()
		value := fmt.Sprintf(`{"username":%q,"password":%q}`, username, password)
		pair := decode[struct{ Data auth.TokenPair }](t,
			send(t, router, http.MethodPost, "/admin/auth/tokens", "", value, http.StatusOK)).Data
		if pair.AccessToken == "" {
			t.Fatal("login did not return an access token")
		}
		return pair.AccessToken
	}
	admin, manager := login("test-owner"), login("test-manager")
	base := fmt.Sprintf("/admin/roles/%d/scopes", targetRole.ID)
	grant := func(key string, mask int) string {
		return fmt.Sprintf(`{"scope_id":%d,"permissions":%d}`, scopeIDs[key], mask)
	}
	type result struct {
		Data roles.Assignment `json:"data"`
	}
	type group struct {
		Success bool               `json:"success"`
		Data    []roles.Assignment `json:"data"`
		Errors  []httpapi.Issue    `json:"errors"`
	}
	get(t, router, base, "", http.StatusUnauthorized)
	get(t, router, "/admin/roles/999999/scopes", manager, http.StatusNotFound)
	send(t, router, http.MethodPost, base, manager, grant("network", 2), http.StatusForbidden)
	created := decode[result](t, send(t, router, http.MethodPost, base, manager, grant("network", 5), http.StatusCreated)).Data
	if created.RoleID != targetRole.ID || created.ScopeID != scopeIDs["network"] || created.Permissions != 5 {
		t.Fatalf("unexpected assignment: %+v", created)
	}
	send(t, router, http.MethodPost, base, manager, grant("network", 5), http.StatusConflict)

	mixed := fmt.Sprintf(`{"items":[%s,{"scope_id":999999,"permissions":1},%s,%s]}`,
		grant("storage", 1), grant("storage", 1), grant("audit", 4))
	batch := decode[group](t, send(t, router, http.MethodPost, base+"/batch", manager, mixed, http.StatusOK))
	if !batch.Success || len(batch.Data) != 1 || batch.Data[0].ScopeID != scopeIDs["storage"] ||
		len(batch.Errors) != 3 || batch.Errors[0].Code != "scope_not_found" ||
		batch.Errors[1].Code != "duplicate_scope" || batch.Errors[2].Code != "scope_delegation_denied" ||
		batch.Errors[2].Location[1] != float64(3) {
		t.Fatalf("unexpected partial result: %+v", batch)
	}

	none := decode[group](t, send(t, router, http.MethodPost, base+"/batch", manager,
		`{"items":[`+grant("audit", 1)+`]}`, http.StatusUnprocessableEntity))
	if none.Success || len(none.Data) != 0 || len(none.Errors) != 1 || none.Errors[0].Code != "scope_delegation_denied" {
		t.Fatalf("unexpected all-rejected result: %+v", none)
	}
	one := decode[group](t, send(t, router, http.MethodPatch, base+"/batch", manager,
		`{"items":[`+grant("storage", 0)+`]}`, http.StatusOK))
	if !one.Success || len(one.Data) != 1 || one.Data[0].Permissions != 0 {
		t.Fatalf("zero mask in a one-item group was lost: %+v", one)
	}
	send(t, router, http.MethodPatch, base+"/batch", manager, `{"items":[]}`, http.StatusUnprocessableEntity)
	send(t, router, http.MethodPatch, base+"/batch", manager, `{"items":[{"scope_id":1}]}`, http.StatusUnprocessableEntity)
	send(t, router, http.MethodPatch, base, manager, `{"scope_id":1,"permissions":16}`, http.StatusUnprocessableEntity)

	page := decode[struct {
		Data []roles.Assignment `json:"data"`
		Meta struct {
			paging.Metadata
			Filters []httpapi.Filter[int64] `json:"filters"`
			Scopes  []scopes.Scope          `json:"scopes"`
		} `json:"meta"`
	}](t, get(t, router, fmt.Sprintf("%s?scope_id=%d&page=2&per_page=1", base, scopeIDs["network"]), manager, http.StatusOK))
	if page.Data == nil || len(page.Data) != 0 || page.Meta.TotalItems != 1 ||
		len(page.Meta.Filters) != 1 || len(page.Meta.Filters[0].Options) != 2 || len(page.Meta.Scopes) != 2 {
		t.Fatalf("unexpected empty page, total or independent options: %+v", page)
	}

	managerPath := fmt.Sprintf("/admin/roles/%d/scopes", managerRole.ID)
	send(t, router, http.MethodPatch, managerPath, admin, grant("network", 1), http.StatusOK)
	send(t, router, http.MethodPatch, base, manager, grant("network", 1), http.StatusForbidden)
	send(t, router, http.MethodDelete, base, manager, fmt.Sprintf(`{"scope_id":%d}`, scopeIDs["network"]), http.StatusForbidden)
	removed := decode[result](t, send(t, router, http.MethodDelete, base, admin,
		fmt.Sprintf(`{"scope_id":%d}`, scopeIDs["network"]), http.StatusOK)).Data
	if removed.ID != created.ID || removed.Permissions != 5 {
		t.Fatalf("unexpected removed assignment: %+v", removed)
	}

	start := make(chan struct{})
	statuses := make(chan int, 2)
	body := grant("audit", 4)
	for range 2 {
		go func() {
			<-start
			req := httptest.NewRequest(http.MethodPost, base, strings.NewReader(body))
			req.Header.Set("Authorization", "Bearer "+admin)
			req.Header.Set("Content-Type", "application/json")
			response := httptest.NewRecorder()
			router.ServeHTTP(response, req)
			statuses <- response.Code
		}()
	}
	close(start)
	first, second := <-statuses, <-statuses
	if first != http.StatusCreated || second != http.StatusConflict {
		if second != http.StatusCreated || first != http.StatusConflict {
			t.Fatalf("concurrent grants returned %d and %d", first, second)
		}
	}

	if _, err := pool.Exec(ctx, "ALTER TABLE tbl_audit_events ADD CONSTRAINT reject_audit_update CHECK (action <> 'role_scope.update') NOT VALID"); err != nil {
		t.Fatal(err)
	}
	send(t, router, http.MethodPatch, base, admin, grant("storage", 1), http.StatusInternalServerError)
	var mask int16
	if err := pool.QueryRow(ctx, "SELECT permissions FROM tbl_role_scopes WHERE role_id = $1 AND scope_id = $2",
		targetRole.ID, scopeIDs["storage"]).Scan(&mask); err != nil || mask != 0 {
		t.Fatalf("failed audit left assignment mask %d, error %v", mask, err)
	}

	var committed int
	if err := pool.QueryRow(ctx, "SELECT count(*) FROM tbl_audit_events WHERE resource_type = 'role_scope'").Scan(&committed); err != nil {
		t.Fatal(err)
	}
	if committed != 6 {
		t.Fatalf("audit recorded %d successful changes, want 6", committed)
	}
}
