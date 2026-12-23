package main

import "strings"

func category(r *request) any {
	var in categoryInput
	r.bind(&in)
	return applyCategory(r.service, in)
}
func saveProduct(r *request) any {
	var in saveProductInput
	r.bind(&in)
	return applySaveProduct(r.service, in)
}
func maintain(r *request) any {
	var in maintainInput
	r.bind(&in)
	return applyMaintain(r.service, in, r.id(), r.Param("action"))
}
func dashboard(r *request) any {
	return r.one(`SELECT
 (SELECT count(*) FROM product WHERE status='ON_SALE') live,
 (SELECT count(*) FROM product WHERE status='DRAFT') drafts,
 (SELECT count(*) FROM product WHERE status='ON_SALE' AND stock between 1 and 5) low,
 (SELECT count(*) FROM product WHERE status='ON_SALE' AND stock=0) sold,
 (SELECT count(*) FROM sales_order WHERE status='PAID') paid,
 (SELECT count(*) FROM sales_order WHERE status='SHIPPED') shipped,
 (SELECT count(*) FROM sales_order WHERE status='COMPLETED') completed,
 (SELECT count(*) FROM store_user WHERE role='CUSTOMER' AND status='ENABLED') enabled,
 (SELECT count(*) FROM store_user WHERE role='CUSTOMER' AND status='DISABLED') disabled,
 (SELECT count(*) FROM product_review WHERE status='VISIBLE') visible,
 (SELECT count(*) FROM product_review WHERE status='VISIBLE' AND admin_reply IS NULL) unanswered`)
}
func (a routes) admin() {
	a.get("/admin/dashboard", dashboard)
	a.post("/admin/categories", category)
	a.post("/admin/products", saveProduct)
	a.post("/admin/products/:id/:action", maintain)
	a.get("/admin/customers", func(r *request) any {
		return r.page("SELECT id,username,display_name,email,phone,status,created_at FROM store_user WHERE role='CUSTOMER' AND (?::text='' OR status=?) AND strpos(lower(concat_ws(' ',username,display_name,email,phone)),lower(?))>0 ORDER BY id", r.Query("status"), r.Query("status"), strings.TrimSpace(r.Query("q")))
	})
	a.post("/admin/customers/:id", func(r *request) any {
		var in struct{ Status string }
		r.bind(&in)
		require(in.Status == "ENABLED" || in.Status == "DISABLED", 400, "状态错误")
		var old string
		require(r.scan(&old, "SELECT status FROM store_user WHERE role='CUSTOMER' AND id=? FOR UPDATE", r.id()), 404, "顾客不存在")
		if old != in.Status {
			r.exec("UPDATE store_user SET status=? WHERE id=?", in.Status, r.id())
		}
		return nil
	})
	a.get("/admin/reviews", func(r *request) any {
		return r.page("SELECT v.*,u.username,p.name FROM product_review v JOIN store_user u ON u.id=v.user_id JOIN product p ON p.id=v.product_id WHERE (?::text='' OR v.status=?) AND (? OR v.admin_reply IS NULL) AND strpos(lower(concat_ws(' ',p.name,v.content,u.username)),lower(?))>0 ORDER BY v.id DESC", r.Query("status"), r.Query("status"), r.Query("pending") != "1", strings.TrimSpace(r.Query("q")))
	})
	a.post("/admin/reviews/:id", func(r *request) any {
		var in struct{ Status, Reply string }
		r.bind(&in)
		require(in.Status == "VISIBLE" || in.Status == "HIDDEN", 400, "状态错误")
		reply := strings.TrimSpace(in.Reply)
		require(r.exec("UPDATE product_review SET status=?,admin_reply=nullif(?,''),replied_at=CASE WHEN ?::text='' THEN null WHEN admin_reply=? THEN replied_at ELSE now() END WHERE id=?", in.Status, reply, reply, reply, r.id()) == 1, 404, "评价不存在")
		return nil
	})
}
