package main

import (
	"encoding/json"
	"fmt"
	"golang.org/x/crypto/bcrypt"
	"gorm.io/gorm"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"sync"
	"testing"
)

func openDB(dsn string) *gorm.DB { db, err := connectDB(dsn); check(err); return db }

type client struct {
	t      *testing.T
	h      http.Handler
	cookie *http.Cookie
}

func (c *client) call(path, data string, status int) M {
	c.t.Helper()
	method := "GET"
	if data != "" {
		method = "POST"
	}
	req := httptest.NewRequest(method, "/api/v1"+path, strings.NewReader(data))
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-Campus-Request", "1")
	if c.cookie != nil {
		req.AddCookie(c.cookie)
	}
	w := httptest.NewRecorder()
	c.h.ServeHTTP(w, req)
	if w.Code != status {
		c.t.Fatalf("%s got %d want %d: %.160s", path, w.Code, status, w.Body.String())
	}
	if cookies := w.Result().Cookies(); len(cookies) > 0 {
		c.cookie = cookies[0]
	}
	out := M{}
	json.Unmarshal(w.Body.Bytes(), &out)
	return out
}
func TestShop(t *testing.T) {
	dsn := os.Getenv("TEST_DATABASE_URL")
	if dsn == "" {
		t.Skip("requires disposable PostgreSQL database")
	}
	db := openDB(dsn)
	sqlDB, _ := db.DB()
	defer sqlDB.Close()
	schema := "test_" + random()[:12]
	check(db.Exec("CREATE SCHEMA " + schema).Error)
	defer db.Exec("DROP SCHEMA " + schema + " CASCADE")
	sep := "?"
	if strings.Contains(dsn, "?") {
		sep = "&"
	}
	db = openDB(dsn + sep + "search_path=" + schema)
	pool, _ := db.DB()
	defer pool.Close()
	for _, name := range []string{"schema.sql", "sessions.sql", "demo.sql"} {
		b, e := os.ReadFile(name)
		check(e)
		_, e = pool.Exec(string(b))
		check(e)
	}
	for range 2 {
		if err := migrate(db); err != nil {
			t.Fatal(err)
		}
	}
	var applied int
	check(db.Raw("SELECT count(*) FROM schema_migrations").Scan(&applied).Error)
	entries, _ := migrations.ReadDir("migrations")
	if applied != len(entries) {
		t.Fatal("unexpected migration history")
	}
	tx := db.Begin()
	check(tx.Exec("UPDATE schema_migrations SET checksum='changed'").Error)
	err := migrate(tx)
	tx.Rollback()
	if err == nil || !strings.Contains(err.Error(), "mismatch") {
		t.Fatal("migration drift not rejected", err)
	}
	hash, _ := bcrypt.GenerateFromPassword([]byte("TestOnly-123"), bcrypt.MinCost)
	check(db.Exec("UPDATE store_user SET password_hash=?", string(hash)).Error)
	h := router(db)
	// Force a change exactly between successful password verification and the lock.
	h.POST("/test-only", wrap(db, "CUSTOMER", false, func(r *request) endpoint {
		finish := prepareLogin(r)
		check(db.Exec("UPDATE store_user SET status='DISABLED' WHERE username='bob'").Error)
		check(db.Exec("UPDATE store_user SET status='ENABLED' WHERE username='bob'").Error)
		return finish
	}))
	stale := httptest.NewRequest("POST", "/test-only", strings.NewReader(`{"username":"bob","password":"TestOnly-123"}`))
	stale.Header.Set("X-Campus-Request", "1")
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, stale)
	if rec.Code != 401 || len(rec.Result().Cookies()) != 0 {
		t.Fatalf("stale login accepted: %d", rec.Code)
	}
	loginAs := func(name, prefix string) *client {
		c := &client{t, h, nil}
		c.call(prefix+"/login", fmt.Sprintf(`{"username":"%s","password":"TestOnly-123"}`, name), 200)
		return c
	}
	a := loginAs("alice", "")
	b := loginAs("bob", "")
	admin := loginAs("admin", "/admin")
	a.call("/admin/orders", "", 401)
	if admin.call("/admin/customers?q=alice&size=1", "", 200)["total"] != 1.0 {
		t.Fatal("customer filter")
	}
	if admin.call("/admin/reviews?pending=1&size=2", "", 200)["total"] != 3.0 {
		t.Fatal("review filter")
	}
	a.call("/products/1", "", 200)
	a.call("/products?page=0", "", 400)
	a.call("/products?size=51", "", 400)
	page := a.call("/products?page=2&size=5", "", 200)
	if page["total"] != 54.0 || len(page["items"].([]any)) != 5 {
		t.Fatal(page)
	}
	empty := a.call("/orders?size=10&page=100", "", 200)
	if empty["total"] != 5.0 || len(empty["items"].([]any)) != 0 {
		t.Fatal(empty)
	}
	typed := a.call("/products?theme=1&type=文具&page=1", "", 200)
	if typed["total"].(float64) < 1 {
		t.Fatal(typed)
	}
	a.call("/products?q=100%25", "", 200)
	check(db.Exec("DELETE FROM cart_item").Error)
	var box int
	db.Raw("SELECT id FROM product WHERE sku='CSU-GRAD-BOX-01'").Scan(&box)
	a.call("/cart", `{"productId":1,"quantity":2}`, 200)
	a.call("/cart", fmt.Sprintf(`{"productId":%d,"quantity":1}`, box), 200)
	c := a.call("/checkout", "{}", 200)
	if c["total"].(M)["amount"] != 85.0 {
		t.Fatal(c)
	}
	data := fmt.Sprintf(`{"key":"%s","name":"林","phone":"12345","address":"校园路","total":1}`, c["key"])
	verifyRollback(t, db, a, data)
	id := a.call("/orders", data, 200)["id"]
	path := fmt.Sprintf("/orders/%.0f", id)
	a.call("/orders", data, 409)
	b.call(path, "", 404)
	a.call(path+"/fail", "{}", 200)
	a.call(path+"/pay", "{}", 200)
	a.call(path+"/pay", "{}", 200)
	a.call(path+"/cancel", "{}", 409)
	admin.call("/admin"+path+"/ship", "{}", 200)
	a.call(path+"/complete", "{}", 200)
	itemID := a.call(path, "", 200)["items"].([]any)[0].(M)["id"]
	reviewPath := fmt.Sprintf("/reviews/%.0f", itemID)
	b.call(reviewPath, `{"rating":5,"content":"测试"}`, 404)
	a.call(reviewPath, `{"rating":5,"content":"测试"}`, 200)
	a.call(reviewPath, `{"rating":5,"content":"测试"}`, 409)
	if a.call(path, "", 200)["order"].(M)["total_amount"] != 85.0 {
		t.Fatal("client price used")
	}
	a.call(path+"/repeat", "{}", 200)
	next := a.call("/checkout", "{}", 200)
	check(db.Exec("UPDATE product SET stock=0 WHERE id=1").Error)
	a.call("/checkout", "{}", 409)
	check(db.Exec("UPDATE product SET stock=8 WHERE id=1").Error)
	a.call("/orders", strings.Replace(data, c["key"].(string), next["key"].(string), 1), 409)
	next = a.call("/checkout", "{}", 200)
	check(db.Exec("UPDATE product SET price=price+1 WHERE id=1").Error)
	a.call("/orders", strings.Replace(data, c["key"].(string), next["key"].(string), 1), 409)
	check(db.Exec("DELETE FROM cart_item").Error)
	check(db.Exec("UPDATE product SET stock=1 WHERE id=1").Error)
	race(t, db, a, b)
	testAdmin(t, db, a, b, admin)
	testRegistration(t, db)
}
func race(t *testing.T, db *gorm.DB, a, b *client) {
	var wg sync.WaitGroup
	results := make(chan int, 2)
	start := make(chan bool)
	for _, c := range []*client{a, b} {
		c.call("/cart", `{"productId":1,"quantity":1}`, 200)
		key := c.call("/checkout", "{}", 200)["key"]
		wg.Add(1)
		go func() {
			defer wg.Done()
			<-start
			req := httptest.NewRequest("POST", "/api/v1/orders", strings.NewReader(fmt.Sprintf(`{"key":"%s","name":"A","phone":"12345","address":"B"}`, key)))
			req.AddCookie(c.cookie)
			req.Header.Set("X-Campus-Request", "1")
			w := httptest.NewRecorder()
			c.h.ServeHTTP(w, req)
			results <- w.Code
		}()
	}
	close(start)
	wg.Wait()
	codes := map[int]int{}
	codes[<-results]++
	codes[<-results]++
	var stock, rows int
	db.Raw("SELECT stock FROM product WHERE id=1").Scan(&stock)
	db.Raw("SELECT count(*) FROM cart_item").Scan(&rows)
	if codes[200] != 1 || codes[409] != 1 || stock != 0 || rows != 1 {
		t.Fatal(codes, stock, rows)
	}
}
