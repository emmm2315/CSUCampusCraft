package main

import (
	"encoding/json"
	"strings"
)

type Shipping struct{ Name, Phone, Address string }

func (s *Shipping) validate() {
	s.Name = strings.TrimSpace(s.Name)
	s.Phone = strings.TrimSpace(s.Phone)
	s.Address = strings.TrimSpace(s.Address)
	require(valid(s.Name, 50) && valid(s.Phone, 30) && valid(s.Address, 255), 400, "请检查收货人、电话和详细地址")
}
func lockBasket(r *request) json.RawMessage {
	var ids []int64
	r.scan(&ids, "SELECT p.id"+lines+" ORDER BY p.id FOR UPDATE OF p", r.uid)
	if len(ids) == 0 || r.count("SELECT count(*)"+lines+" AND (p.status<>'ON_SALE' OR p.stock<c.quantity)", r.uid) > 0 {
		return nil
	}
	return r.list("SELECT c.id,c.product_id,c.quantity,c.version,p.price"+lines+" ORDER BY p.id", r.uid)
}

// Return a conflict after committing only the invalidation, before any order writes.
func discard(r *request) failure {
	r.exec("UPDATE web_session SET confirmation=NULL,confirmation_key=NULL,confirmed_until=NULL WHERE token=?", r.token)
	return failure{409, "购物车或商品已变化，请重新确认"}
}
func confirm(r *request) any {
	snap := lockBasket(r)
	if snap == nil {
		return discard(r)
	}
	key := random()
	r.exec("UPDATE web_session SET confirmation=?::jsonb,confirmation_key=?,confirmed_until=now()+interval '10 minutes' WHERE token=?", string(snap), key, r.token)
	return M{"key": key, "items": basket(r), "total": r.one("SELECT sum(p.price*c.quantity) amount"+lines, r.uid)}
}
func place(r *request) any {
	var in struct {
		Shipping
		Key string
	}
	r.bind(&in)
	in.validate()
	snap := lockBasket(r)
	if snap == nil {
		return discard(r)
	}
	if r.count("SELECT count(*) FROM web_session WHERE token=? AND confirmation_key=? AND confirmed_until>clock_timestamp() AND confirmation=?::jsonb", r.token, in.Key, string(snap)) != 1 {
		if r.count("SELECT count(*) FROM web_session WHERE token=? AND confirmation_key=?", r.token, in.Key) == 1 {
			return discard(r)
		}
		panic(failure{409, "请使用最新的结算确认"})
	}
	no := "CC" + random()[:24]
	var id int64
	r.scan(&id, "INSERT INTO sales_order(order_no,user_id,total_amount,receiver_name,receiver_phone,receiver_address) SELECT ?,?,sum(p.price*c.quantity),?,?,?"+lines+" RETURNING id", no, r.uid, in.Name, in.Phone, in.Address, r.uid)
	n := r.exec("INSERT INTO sales_order_item(order_id,product_id,sku_snapshot,product_name_snapshot,cover_image_snapshot,unit_price,quantity,line_amount) SELECT ?,p.id,p.sku,p.name,p.cover_image,p.price,c.quantity,p.price*c.quantity"+lines, id, r.uid)
	require(n > 0 && r.exec("UPDATE product p SET stock=p.stock-c.quantity,version=p.version+1 FROM cart_item c WHERE p.id=c.product_id AND c.user_id=? AND p.stock>=c.quantity", r.uid) == n, 409, "库存变化")
	require(r.exec("DELETE FROM cart_item WHERE user_id=?", r.uid) == n, 409, "购物车已变化")
	r.exec("UPDATE web_session SET confirmation=NULL,confirmation_key=NULL WHERE token=?", r.token)
	return M{"id": id, "order_no": no}
}
func ordersList(r *request) any {
	q := "SELECT o.*,u.username FROM sales_order o JOIN store_user u ON u.id=o.user_id WHERE true"
	args := []any{}
	if r.role == "CUSTOMER" {
		q += " AND o.user_id=?"
		args = append(args, r.uid)
	} else if v := r.Query("user"); v != "" {
		q += " AND o.user_id=?"
		args = append(args, number(v))
	}
	if s := r.Query("status"); s != "" {
		q += " AND o.status=?"
		args = append(args, s)
	}
	if s := strings.TrimSpace(r.Query("q")); s != "" {
		q += " AND lower(o.order_no)=lower(?)"
		args = append(args, s)
	}
	return r.list(q+" ORDER BY o.created_at DESC,o.id DESC", args...)
}
func orderDetail(r *request) any {
	id := r.id()
	o := r.one("SELECT * FROM sales_order WHERE id=? AND (user_id=? OR ?)", id, r.uid, r.role == "ADMIN")
	return M{"order": o, "items": r.list("SELECT i.*,v.content,v.rating,v.admin_reply FROM sales_order_item i LEFT JOIN product_review v ON v.order_item_id=i.id WHERE i.order_id=? ORDER BY i.id", id)}
}
func transition(r *request) any {
	id := r.id()
	var status string
	require(r.scan(&status, "SELECT status FROM sales_order WHERE id=? AND (user_id=? OR ?) FOR UPDATE", id, r.uid, r.role == "ADMIN"), 404, "订单不存在")
	action := r.Param("action")
	if r.role == "ADMIN" {
		require(action == "ship", 404, "操作不存在")
	} else {
		require(action != "ship", 403, "需要管理员")
	}
	switch action {
	case "pay":
		if status == "PAID" || status == "SHIPPED" || status == "COMPLETED" {
			return nil
		}
		require(status == "PENDING_PAYMENT", 409, "无法付款")
		r.exec("UPDATE sales_order SET status='PAID',payment_method='MOCK',payment_no=?,paid_at=clock_timestamp() WHERE id=?", "MOCK-"+random()[:24], id)
	case "fail":
		require(status == "PENDING_PAYMENT", 409, "当前状态无法模拟失败")
		return M{"message": "模拟支付失败，订单仍待支付"}
	case "cancel":
		if status == "CANCELLED" {
			return nil
		}
		require(status == "PENDING_PAYMENT", 409, "仅待支付订单可以取消")
		var ids []int64
		r.scan(&ids, "SELECT p.id FROM product p JOIN sales_order_item i ON i.product_id=p.id WHERE i.order_id=? ORDER BY p.id FOR UPDATE OF p", id)
		require(len(ids) > 0 && r.exec("UPDATE product p SET stock=p.stock+i.quantity,version=p.version+1 FROM sales_order_item i WHERE i.product_id=p.id AND i.order_id=?", id) == int64(len(ids)), 409, "返库失败")
		r.exec("UPDATE sales_order SET status='CANCELLED',cancelled_at=clock_timestamp() WHERE id=?", id)
	case "ship":
		if status == "SHIPPED" || status == "COMPLETED" {
			return nil
		}
		require(status == "PAID", 409, "订单尚未付款")
		r.exec("UPDATE sales_order SET status='SHIPPED',shipped_at=clock_timestamp() WHERE id=?", id)
	case "complete":
		if status == "COMPLETED" {
			return nil
		}
		require(status == "SHIPPED", 409, "尚未发货")
		r.exec("UPDATE sales_order SET status='COMPLETED',completed_at=clock_timestamp() WHERE id=?", id)
	case "repeat":
		var rows []item
		r.scan(&rows, "SELECT product_id,quantity FROM sales_order_item WHERE order_id=? ORDER BY product_id", id)
		n := 0
		for _, v := range rows {
			n += add(r, v.ProductID, v.Quantity, true)
		}
		return M{"added": n}
	default:
		panic(failure{404, "操作不存在"})
	}
	return nil
}
func (a routes) orders() {
	a.post("/checkout", confirm)
	a.post("/orders", place)
	for _, p := range []string{"", "/admin"} {
		a.get(p+"/orders", ordersList)
		a.get(p+"/orders/:id", orderDetail)
		a.post(p+"/orders/:id/:action", transition)
	}
}
