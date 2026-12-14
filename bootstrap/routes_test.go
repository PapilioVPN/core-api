package bootstrap

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"strconv"
	"testing"
	"time"

	"github.com/PapilioVPN/core-api/config"
	"github.com/PapilioVPN/core-api/database/migrations"
	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/PapilioVPN/core-api/internal/paging"
	"github.com/PapilioVPN/core-api/internal/roles"
	"github.com/PapilioVPN/core-api/internal/users"
	web "github.com/goravel/framework/contracts/http"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

func TestOperatorRoutes(t *testing.T) {
	pool := operatorDatabase(t)
	ctx := t.Context()
	roleRepo := roles.NewRepository(pool)
	userRepo := users.NewRepository(pool)

	support, err := roleRepo.Create(ctx, roles.CreateInput{Key: "support", Title: "پشتيبانی", IsActive: true})
	if err != nil {
		t.Fatal(err)
	}
	history, err := roleRepo.Create(ctx, roles.CreateInput{Key: "history", Title: "Archived"})
	if err != nil {
		t.Fatal(err)
	}
	unused, err := roleRepo.Create(ctx, roles.CreateInput{Key: "unused", Title: "Temporary"})
	if err != nil {
		t.Fatal(err)
	}
	if updated, err := roleRepo.Update(ctx, unused.ID, roles.UpdateInput{Title: "Unused", IsActive: true}); err != nil || updated.Title != "Unused" {
		t.Fatalf("update role = %+v, %v", updated, err)
	}

	if _, err := pool.Exec(ctx, "ALTER TABLE tbl_users ALTER COLUMN id RESTART WITH 9007199254740993"); err != nil {
		t.Fatal(err)
	}
	hash := "test-only-private-hash"
	operator, err := userRepo.Create(ctx, users.CreateInput{
		FirstName: "Sara", LastName: "Ahmadi", Username: "sara-admin",
		RoleID: support.ID, IsActive: true, PasswordHash: &hash,
	})
	if err != nil {
		t.Fatal(err)
	}
	reader, err := userRepo.Create(ctx, users.CreateInput{
		FirstName: "Mina", LastName: "Reader", Username: "mina-admin", RoleID: history.ID,
	})
	if err != nil {
		t.Fatal(err)
	}
	if updated, err := userRepo.Update(ctx, reader.ID, users.UpdateInput{
		FirstName: "Mina", LastName: "Reviewer", Username: reader.Username, RoleID: history.ID,
	}); err != nil || updated.LastName != "Reviewer" || updated.IsActive {
		t.Fatalf("update user = %+v, %v", updated, err)
	}
	var scopeID int64
	if err := pool.QueryRow(ctx, "INSERT INTO tbl_scopes (key, title) VALUES ('access', 'Access') RETURNING id").Scan(&scopeID); err != nil {
		t.Fatal(err)
	}
	if _, err := pool.Exec(ctx, "INSERT INTO tbl_role_scopes (role_id, scope_id, permissions) VALUES ($1, $2, 1)", support.ID, scopeID); err != nil {
		t.Fatal(err)
	}
	app := newApplication(config.Development{Port: 8080, AppKey: "test-key-not-for-real-deployment"}, pool, testOperatorIdentity{})
	t.Cleanup(func() { app.Fresh() })
	router := app.MakeRoute()
	t.Run("scopes", func(t *testing.T) { testScopeRoutes(t, router, scopeID) })
	if got := get(t, router, "/admin/users", "", http.StatusUnauthorized); !bytes.Contains(got, []byte("authentication_required")) {
		t.Fatalf("missing authentication response = %s", got)
	}
	get(t, router, "/admin/roles", "without-read", http.StatusForbidden)
	get(t, router, "/admin/roles?per_page=101", "read", http.StatusUnprocessableEntity)
	get(t, router, "/admin/roles?title=", "read", http.StatusUnprocessableEntity)

	result := decode[usersPage](t, get(t, router, "/admin/users?page=1&per_page=1&q="+url.QueryEscape("ADMIN"), "read", http.StatusOK))
	if len(result.Data) != 1 || result.Data[0].ID != operator.ID || !result.Meta.HasNext ||
		result.Meta.TotalItems != 2 || result.Meta.TotalPages != 2 || result.Meta.Pager != result.Meta.Metadata {
		t.Fatalf("unexpected first user page = %+v", result)
	}

	emptyURL := fmt.Sprintf("/admin/users?role_id=%d&q=Sara&per_page=1&page=2", support.ID)
	empty := decode[usersPage](t, get(t, router, emptyURL, "read", http.StatusOK))
	if empty.Data == nil || len(empty.Data) != 0 || empty.Meta.TotalItems != 1 || !empty.Meta.HasPrev || empty.Meta.HasNext {
		t.Fatalf("unexpected empty page = %+v", empty)
	}
	if len(empty.Meta.Roles) != 2 || len(empty.Meta.Filters) != 2 ||
		empty.Meta.Filters[0].Options[0].Count != 1 || len(empty.Meta.Filters[1].Options) != 2 ||
		empty.Meta.Filters[1].Options[0].Count != 1 || empty.Meta.Filters[1].Options[1].Count != 1 {
		t.Fatalf("filter metadata changed with search or page = %+v", empty.Meta)
	}
	noUsers := decode[usersPage](t, get(t, router, "/admin/users?role_id="+strconv.FormatInt(unused.ID, 10), "read", http.StatusOK))
	if noUsers.Meta.TotalItems != 0 || noUsers.Meta.Filters[0].Options[0].Count != 0 {
		t.Fatalf("selected role with zero users missing from metadata = %+v", noUsers.Meta)
	}
	literal := decode[usersPage](t, get(t, router, "/admin/users?q=%25", "read", http.StatusOK))
	if literal.Meta.TotalItems != 0 || len(literal.Meta.Roles) != 2 {
		t.Fatalf("wildcard changed the search or its metadata = %+v", literal)
	}

	rolePage := decode[struct {
		Data []roles.Details `json:"data"`
		Meta paging.Metadata `json:"meta"`
	}](t, get(t, router, "/admin/roles?title="+url.QueryEscape("پشتیبانی"), "read", http.StatusOK))
	if rolePage.Meta.TotalItems != 1 || len(rolePage.Data) != 1 || rolePage.Data[0].ID != support.ID ||
		len(rolePage.Data[0].Scopes) != 1 || rolePage.Data[0].Scopes[0].ScopeID != scopeID {
		t.Fatalf("unexpected role page = %+v", rolePage)
	}
	roleDetail := decode[struct {
		Data roles.Details `json:"data"`
	}](t, get(t, router, "/admin/roles/"+strconv.FormatInt(history.ID, 10), "read", http.StatusOK))
	if roleDetail.Data.ID != history.ID || roleDetail.Data.Scopes == nil || len(roleDetail.Data.Scopes) != 0 {
		t.Fatalf("unexpected role detail = %+v", roleDetail)
	}

	detailURL := "/admin/users/" + strconv.FormatInt(operator.ID, 10)
	body := get(t, router, detailURL, "read", http.StatusOK)
	if bytes.Contains(body, []byte(hash)) || bytes.Contains(body, []byte("hashed_password")) ||
		!bytes.Contains(body, []byte(strconv.FormatInt(operator.ID, 10))) || !bytes.Contains(body, []byte(`"email":null`)) {
		t.Fatal("account detail changed credential privacy, bigint precision or nullable email")
	}
	if deleted, err := userRepo.Delete(ctx, operator.ID); err != nil || deleted.ID != operator.ID {
		t.Fatalf("delete user = %+v, %v", deleted, err)
	}
	get(t, router, detailURL, "read", http.StatusNotFound)
	if deleted, err := roleRepo.Delete(ctx, support.ID); err != nil || deleted.ID != support.ID {
		t.Fatalf("delete role = %+v, %v", deleted, err)
	}
	if _, err := roleRepo.Get(ctx, support.ID); !errors.Is(err, roles.ErrNotFound) {
		t.Fatalf("read deleted role = %v", err)
	}

	t.Run("administrator session", func(t *testing.T) { testAdminSession(t, pool, router) })
}

type usersPage struct {
	Data []struct {
		ID int64 `json:"id"`
	} `json:"data"`
	Meta struct {
		paging.Metadata
		Pager   paging.Metadata `json:"pager"`
		Roles   []roles.Role    `json:"roles"`
		Filters []struct {
			Options []struct {
				Count int64 `json:"count"`
			} `json:"options"`
		} `json:"filters"`
	} `json:"meta"`
}

func operatorDatabase(t *testing.T) *pgxpool.Pool {
	t.Helper()
	dsn := os.Getenv("CORE_API_TEST_DATABASE_URL")
	if dsn == "" {
		t.Skip("set CORE_API_TEST_DATABASE_URL to run the PostgreSQL integration test")
	}
	ctx := t.Context()
	control, err := pgxpool.New(ctx, dsn)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(control.Close)
	schema := pgx.Identifier{fmt.Sprintf("core_api_test_%d", time.Now().UnixNano())}.Sanitize()
	if _, err := control.Exec(ctx, "CREATE SCHEMA "+schema); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() {
		cleanup, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		if _, err := control.Exec(cleanup, "DROP SCHEMA "+schema+" CASCADE"); err != nil {
			t.Error(err)
		}
	})

	cfg, err := pgxpool.ParseConfig(dsn)
	if err != nil {
		t.Fatal(err)
	}
	cfg.ConnConfig.RuntimeParams["search_path"] = schema
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(pool.Close)
	for range 2 {
		if err := migrations.Up(ctx, pool); err != nil {
			t.Fatal(err)
		}
	}
	return pool
}

type testOperatorIdentity struct{}

func (testOperatorIdentity) Signature() string { return "test:operator-identity" }

func (testOperatorIdentity) Handle(ctx web.Context) {
	switch ctx.Request().Origin().Header.Get("Authorization") {
	case "Bearer read":
		ctx.WithContext(identity.WithActor(ctx.Request().Origin().Context(), identity.Actor{UserID: 1, Grants: map[string]int{"access": 1}}))
	case "Bearer write":
		permissions := identity.Read | identity.Create | identity.Update | identity.Delete
		ctx.WithContext(identity.WithActor(ctx.Request().Origin().Context(), identity.Actor{UserID: 1, Grants: map[string]int{"access": int(permissions)}}))
	case "Bearer without-read":
		ctx.WithContext(identity.WithActor(ctx.Request().Origin().Context(), identity.Actor{UserID: 1}))
	}
	ctx.Request().Next()
}

func get(t *testing.T, handler http.Handler, path, credential string, status int) []byte {
	t.Helper()
	return send(t, handler, http.MethodGet, path, credential, "", status)
}

func send(t *testing.T, handler http.Handler, method, path, credential, body string, status int) []byte {
	t.Helper()
	request := httptest.NewRequest(method, path, bytes.NewBufferString(body))
	if body != "" {
		request.Header.Set("Content-Type", "application/json")
	}
	if credential != "" {
		request.Header.Set("Authorization", "Bearer "+credential)
	}
	response := httptest.NewRecorder()
	handler.ServeHTTP(response, request)
	if response.Code != status {
		t.Fatalf("%s %s = %d, want %d, body %s", method, path, response.Code, status, response.Body)
	}
	return response.Body.Bytes()
}

func decode[T any](t *testing.T, data []byte) T {
	t.Helper()
	var value T
	if err := json.Unmarshal(data, &value); err != nil {
		t.Fatal(err)
	}
	return value
}
