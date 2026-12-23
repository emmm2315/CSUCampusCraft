package main

import (
	"strings"
)

type Shipping struct{ Name, Phone, Address string }

func (s *Shipping) validate() {
	s.Name = strings.TrimSpace(s.Name)
	s.Phone = strings.TrimSpace(s.Phone)
	s.Address = strings.TrimSpace(s.Address)
	require(valid(s.Name, 50) && valid(s.Phone, 30) && valid(s.Address, 255), 400, "请检查收货人、电话和详细地址")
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
func (a routes) orders() {
	a.post("/checkout", func(r *request) any { return confirm(r.service) })
	a.post("/orders", place)
	for _, p := range []string{"", "/admin"} {
		a.get(p+"/orders", ordersList)
		a.get(p+"/orders/:id", orderDetail)
		a.post(p+"/orders/:id/:action", transition)
	}
}

func place(r *request) any      { var in submission; r.bind(&in); return submitOrder(r.service, in) }
func transition(r *request) any { return changeState(r.service, r.id(), r.Param("action")) }
