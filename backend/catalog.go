package main

import "strings"

const productSQL = "SELECT p.*,c.name category,c.parent_id theme_id,t.name theme FROM product p JOIN category c ON p.category_id=c.id JOIN category t ON t.id=c.parent_id"

func categories(r *request) any {
	return r.list("SELECT id,name,parent_id,code,sort_order FROM category ORDER BY sort_order,id")
}
func products(r *request) any {
	q := productSQL + " WHERE true"
	args := []any{}
	if r.role == "CUSTOMER" {
		q += " AND p.status='ON_SALE'"
	} else {
		if s := r.Query("status"); s != "" {
			q += " AND p.status=?"
			args = append(args, s)
		}
		switch r.Query("stock") {
		case "LOW":
			q += " AND p.stock between 1 and 5"
		case "SOLD_OUT":
			q += " AND p.stock=0"
		}
	}
	if kind := r.Query("type"); kind != "" {
		require(kind == "文具" || kind == "纪念周边", 400, "类型无效")
		suffix := "_STATIONERY"
		if kind == "纪念周边" {
			suffix = "_SOUVENIR"
		}
		q += " AND right(c.code,?)=?"
		args = append(args, len(suffix), suffix)
	}
	if s := r.Query("theme"); s != "" {
		q += " AND t.id=?"
		args = append(args, number(s))
	}
	if s := r.Query("category"); s != "" {
		q += " AND c.id=?"
		args = append(args, number(s))
	}
	if s := strings.TrimSpace(r.Query("q")); s != "" {
		require(valid(s, 120), 400, "关键词过长")
		q += " AND strpos(lower(p.name),lower(?))>0"
		args = append(args, s)
	}
	sort := map[string]string{"": "p.sort_order,p.id", "new": "p.created_at DESC,p.id DESC", "low": "p.price,p.id", "high": "p.price DESC,p.id"}[r.Query("sort")]
	require(sort != "", 400, "排序无效")
	return r.page(q+" ORDER BY "+sort, args...)
}
func detail(r *request) any {
	id := r.id()
	q := productSQL + " WHERE p.id=?"
	if r.role == "CUSTOMER" {
		q += " AND p.status='ON_SALE'"
	}
	return M{"product": r.one(q, id), "images": r.list("SELECT * FROM product_image WHERE product_id=? ORDER BY sort_order,id", id),
		"reviews":  r.list("SELECT u.display_name,v.rating,v.content,v.admin_reply,v.created_at FROM product_review v JOIN store_user u ON v.user_id=u.id WHERE v.product_id=? AND v.status='VISIBLE' ORDER BY v.id DESC", id),
		"favorite": r.count("SELECT count(*) FROM product_favorite WHERE user_id=? AND product_id=?", r.uid, id) > 0}
}
func (a routes) catalog() {
	for path, fn := range map[string]endpoint{"/categories": categories, "/products": products, "/products/:id": detail} {
		a.route("GET", path, false, fn)
		a.get("/admin"+path, fn)
	}
	a.get("/favorites", func(r *request) any {
		return r.list(productSQL+" JOIN product_favorite f ON f.product_id=p.id WHERE f.user_id=? ORDER BY f.id DESC", r.uid)
	})
	a.post("/favorites/:id", func(r *request) any {
		var in struct{ Save *bool }
		r.bind(&in)
		require(in.Save != nil, 400, "请选择收藏状态")
		if !*in.Save {
			r.exec("DELETE FROM product_favorite WHERE product_id=? AND user_id=?", r.id(), r.uid)
			return nil
		}
		require(r.count("SELECT count(*) FROM product WHERE id=? AND status='ON_SALE'", r.id()) == 1, 404, "商品已下架")
		if r.count("SELECT count(*) FROM product_favorite WHERE user_id=? AND product_id<>?", r.uid, r.id()) >= 100 {
			panic(failure{409, "收藏最多 100 件"})
		}
		r.exec("INSERT INTO product_favorite(user_id,product_id) VALUES(?,?) ON CONFLICT DO NOTHING", r.uid, r.id())
		return nil
	})
}
