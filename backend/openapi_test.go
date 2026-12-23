package main

import (
	"encoding/json"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestContract(t *testing.T) {
	engine := router(nil)
	rec := httptest.NewRecorder()
	engine.ServeHTTP(rec, httptest.NewRequest("GET", "/api/openapi.json", nil))
	var spec struct {
		Paths map[string]map[string]struct {
			Parameters []struct{ Name string }
			Security   []M
		}
	}
	if err := json.Unmarshal(rec.Body.Bytes(), &spec); err != nil {
		t.Fatal(err)
	}
	for _, route := range engine.Routes() {
		path := strings.TrimPrefix(route.Path, "/api/v1")
		if path == "/api/openapi.json" {
			continue
		}
		name := strings.NewReplacer(":id", "{id}", ":action", "{action}").Replace(path)
		op, ok := spec.Paths[name][strings.ToLower(route.Method)]
		if !ok {
			t.Fatal(route)
		}
		if route.Method == "POST" {
			found := false
			for _, p := range op.Parameters {
				if p.Name == "X-Campus-Request" {
					found = true
				}
			}
			if !found {
				t.Fatal("missing CSRF header", name)
			}
		}
		if strings.Contains(path, ":action") && len(actions[path]) == 0 {
			t.Fatal("missing actions", path)
		}
		if strings.HasPrefix(path, "/admin/") && path != "/admin/login" && path != "/admin/session" && len(op.Security) == 0 {
			t.Fatal("admin authorization missing", name)
		}
	}
}

func TestErrorContract(t *testing.T) {
	engine := router(nil)
	for _, route := range []string{"/api/v1/login", "/api/v1/missing"} {
		w := httptest.NewRecorder()
		engine.ServeHTTP(w, httptest.NewRequest("POST", route, nil))
		var response struct{ Code, Error, RequestID string }
		if json.Unmarshal(w.Body.Bytes(), &response) != nil || response.RequestID == "" || response.RequestID != w.Header().Get("X-Request-ID") || response.Code == "" || response.Error == "" {
			t.Fatal(w.Body.String())
		}
	}
}
