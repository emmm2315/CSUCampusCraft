package main

import (
	"context"
	"fmt"
	"gorm.io/gorm"
	"io"
	"net/http"
	"strings"
	"testing"
)

type mockVerify func(*http.Request) (*http.Response, error)

func (m mockVerify) RoundTrip(req *http.Request) (*http.Response, error) { return m(req) }
func testRegistration(t *testing.T, db *gorm.DB) {
	pool, err := db.DB()
	check(err)
	action, host, success := "register", "craft.example.org", true
	v := challenge{Site: "public", Secret: "private", Host: host, client: &http.Client{Transport: mockVerify(func(req *http.Request) (*http.Response, error) {
		if n := pool.Stats().InUse; n != 0 {
			t.Errorf("external verification holds %d PostgreSQL connections", n)
		}
		if req.URL.Host != "challenges.cloudflare.com" || req.FormValue("response") != "sample" || req.FormValue("secret") != "private" {
			t.Fatal("unexpected verification request")
		}
		return &http.Response{StatusCode: 200, Body: io.NopCloser(strings.NewReader(fmt.Sprintf(`{"success":%t,"hostname":"%s","action":"%s"}`, success, host, action)))}, nil
	})}}
	c := &client{t, configuredRouter(db, false, v), nil}
	payload := `{"username":"Craft_123","password":"TestPass-897","repeat":"TestPass-897","role":"ADMIN","turnstileToken":"sample"}`
	for _, response := range []string{"timeout", "unavailable", "invalid-json"} {
		bad := v
		bad.client = &http.Client{Transport: mockVerify(func(*http.Request) (*http.Response, error) {
			if pool.Stats().InUse != 0 {
				t.Error("connection held while waiting for provider")
			}
			if response == "timeout" {
				return nil, context.DeadlineExceeded
			}
			status := 200
			if response == "unavailable" {
				status = 503
			}
			return &http.Response{StatusCode: status, Body: io.NopCloser(strings.NewReader("unreadable"))}, nil
		})}
		blocked := &client{t, configuredRouter(db, false, bad), nil}
		for _, path := range []string{"/register", "/login", "/admin/login"} {
			result := blocked.call(path, payload, 503)
			if result["code"] != "CHALLENGE_UNAVAILABLE" || blocked.cookie != nil {
				t.Fatal(response, path, result)
			}
		}
	}
	c.call("/register", strings.Replace(payload, "sample", "", 1), 403)
	host = "other.example.org"
	c.call("/register", payload, 403)
	host = v.Host
	action = "login"
	c.call("/register", payload, 403)
	action = "register"
	success = false
	c.call("/register", payload, 403)
	success = true
	c.call("/register", payload, 200)
	if c.call("/session", "", 200)["user"].(M)["role"] != "CUSTOMER" {
		t.Fatal("unexpected role")
	}
	c.call("/register", strings.Replace(payload, "Craft_123", "craft_123", 1), 409)
	c.call("/logout", "{}", 200)
	c.call("/login", payload, 403)
	action = "login"
	c.call("/login", payload, 200)
	c.call("/admin/login", payload, 403)
	c.call("/admin/dashboard", "", 401)
}
