package bootstrap

import (
	"bytes"
	"net/http"
	"strconv"
	"testing"

	"github.com/PapilioVPN/core-api/internal/paging"
	"github.com/PapilioVPN/core-api/internal/scopes"
)

func testScopeRoutes(t *testing.T, router http.Handler, assignedID int64) {
	t.Helper()
	const collection = "/admin/scopes"
	const payload = `{"key":"reporting","title":"Reporting","description":"Example scope"}`

	get(t, router, collection, "", http.StatusUnauthorized)
	send(t, router, http.MethodPost, collection, "read", payload, http.StatusForbidden)

	created := readScope(t, send(t, router, http.MethodPost, collection, "write", payload, http.StatusCreated))
	if created.ID < 1 || created.Key != "reporting" || !created.IsActive || created.Description == nil {
		t.Fatalf("unexpected scope after create: %+v", created)
	}
	send(t, router, http.MethodPost, collection, "write", payload, http.StatusConflict)

	path := collection + "/" + strconv.FormatInt(created.ID, 10)
	send(t, router, http.MethodPatch, path, "read", `{"is_active":false}`, http.StatusForbidden)
	updated := readScope(t, send(t, router, http.MethodPatch, path, "write", `{"is_active":false}`, http.StatusOK))
	if updated.Key != created.Key || updated.Title != created.Title || updated.IsActive ||
		updated.Description == nil || *updated.Description != *created.Description {
		t.Fatalf("partial edit changed an omitted field: %+v", updated)
	}
	updated = readScope(t, send(t, router, http.MethodPatch, path, "write", `{"description":null}`, http.StatusOK))
	if updated.Description != nil || updated.IsActive {
		t.Fatalf("description clear changed another field: %+v", updated)
	}

	send(t, router, http.MethodPatch, path, "write", `{"key":"rename"}`, http.StatusBadRequest)
	send(t, router, http.MethodPatch, path, "write", `{"title":null}`, http.StatusUnprocessableEntity)
	send(t, router, http.MethodPatch, path, "write", `{}`, http.StatusUnprocessableEntity)
	get(t, router, path, "read", http.StatusOK)

	page := decode[struct {
		Data []scopes.Scope `json:"data"`
		Meta struct {
			paging.Metadata
			Filters []struct {
				Options []struct {
					Count int64 `json:"count"`
				} `json:"options"`
			} `json:"filters"`
		} `json:"meta"`
	}](t, get(t, router, collection+"?title=report&is_active=false&page=2&per_page=1", "read", http.StatusOK))
	if page.Data == nil || len(page.Data) != 0 || page.Meta.TotalItems != 1 || len(page.Meta.Filters) != 1 ||
		len(page.Meta.Filters[0].Options) != 2 || page.Meta.Filters[0].Options[0].Count != 1 ||
		page.Meta.Filters[0].Options[1].Count != 1 {
		t.Fatalf("unexpected scope page or independent filters: %+v", page)
	}

	assigned := collection + "/" + strconv.FormatInt(assignedID, 10)
	body := send(t, router, http.MethodDelete, assigned, "write", "", http.StatusConflict)
	if !bytes.Contains(body, []byte(`"scope_assigned"`)) {
		t.Fatalf("assigned scope returned the wrong conflict: %s", body)
	}
	send(t, router, http.MethodDelete, path, "read", "", http.StatusForbidden)
	if deleted := readScope(t, send(t, router, http.MethodDelete, path, "write", "", http.StatusOK)); deleted.ID != created.ID {
		t.Fatalf("delete returned the wrong scope: %+v", deleted)
	}
	get(t, router, path, "read", http.StatusNotFound)

	spec := get(t, router, "/openapi.yaml", "", http.StatusOK)
	if !bytes.Contains(spec, []byte("/admin/scopes/{id}:")) {
		t.Fatal("OpenAPI does not document scope detail")
	}
	ui := get(t, router, "/swagger/index.html", "", http.StatusOK)
	if !bytes.Contains(ui, []byte("/openapi.yaml")) {
		t.Fatal("Swagger UI does not load the served OpenAPI document")
	}
}

func readScope(t *testing.T, body []byte) scopes.Scope {
	t.Helper()
	return decode[struct {
		Data scopes.Scope `json:"data"`
	}](t, body).Data
}
