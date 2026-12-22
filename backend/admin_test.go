package main

import (
	"fmt"
	"gorm.io/gorm"
	"testing"
)

func testAdmin(t *testing.T, db *gorm.DB, a, b, admin *client) {
	t.Helper()
	admin.call("/admin/categories", `{"code":"TEST","name":"临时主题"}`, 200)
	admin.call("/admin/categories", `{"code":"TEST","name":"另一主题"}`, 409)
	admin.call("/admin/products", `{"sku":"TEST-01","name":"文创","price":"9.99","category":101,"stock":10}`, 200)
	var id int64
	db.Raw("SELECT id FROM product WHERE sku='TEST-01'").Scan(&id)
	p := fmt.Sprintf("/admin/products/%d/", id)
	admin.call("/admin/products", fmt.Sprintf(`{"id":%d,"name":"文创2","price":"9.99","category":101,"version":0}`, id), 200)
	admin.call(p+"status", `{"version":0,"status":"ON_SALE"}`, 409)
	admin.call(p+"image", `{"version":1,"path":"images/demo.svg"}`, 200)
	admin.call(p+"restock", `{"quantity":3}`, 200)
	admin.call(p+"status", `{"version":3,"status":"ON_SALE"}`, 200)
	var qty int
	db.Raw("SELECT stock FROM product WHERE id=?", id).Scan(&qty)
	if qty != 13 {
		t.Fatal(qty)
	}
	admin.call("/admin/reviews/1", `{"status":"HIDDEN","reply":"收到"}`, 200)
	a.call("/addresses", `{"name":"林","phone":"12345","address":"A","default":true}`, 200)
	a.call("/profile", `{"name":"林","email":"test@example.org"}`, 200)
	a.call("/cart", "", 200)
	var uid int
	db.Raw("SELECT id FROM store_user WHERE username='bob'").Scan(&uid)
	path := fmt.Sprintf("/admin/customers/%d", uid)
	admin.call(path, `{"status":"DISABLED"}`, 200)
	admin.call(path, `{"status":"ENABLED"}`, 200)
	b.call("/cart", "", 401)
	a.call("/password", `{"old":"TestOnly-123","new":"TestNew-345","repeat":"TestNew-345"}`, 200)
	a.call("/cart", "", 401)
}
