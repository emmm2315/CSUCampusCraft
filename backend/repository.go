package main

import (
	"encoding/json"
	"gorm.io/gorm"
)

type repository struct{ db *gorm.DB }

func (r *repository) exec(q string, args ...any) int64 {
	res := r.db.Exec(q, args...)
	check(res.Error)
	return res.RowsAffected
}
func (r *repository) scan(v any, q string, args ...any) bool {
	res := r.db.Raw(q, args...).Scan(v)
	check(res.Error)
	return res.RowsAffected > 0
}
func (r *repository) count(q string, args ...any) int64 {
	var n int64
	r.scan(&n, q, args...)
	return n
}
func (r *repository) list(q string, args ...any) json.RawMessage {
	var s string
	r.scan(&s, "SELECT coalesce(json_agg(t),'[]')::text FROM ("+q+") t", args...)
	return json.RawMessage(s)
}
func (r *repository) one(q string, args ...any) json.RawMessage {
	var s string
	require(r.scan(&s, "SELECT row_to_json(t)::text FROM ("+q+") t", args...), 404, "记录不存在")
	return json.RawMessage(s)
}

const lines = " FROM cart_item c JOIN product p ON p.id=c.product_id WHERE c.user_id=?"

func basket(r *service) json.RawMessage {
	return r.list("SELECT c.*,p.name,p.sku,p.cover_image,p.price,p.stock,p.status,p.price*c.quantity subtotal,CASE WHEN p.status<>'ON_SALE' THEN '已下架' WHEN p.stock=0 THEN '已售罄' WHEN p.stock<c.quantity THEN '超出库存' ELSE '' END reason"+lines+" ORDER BY c.id", r.uid)
}
