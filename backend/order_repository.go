package main

import "encoding/json"

func (db *repository) lockProducts(dst *[]int64, userID int64) bool {
	return db.scan(dst, "SELECT p.id"+lines+" ORDER BY p.id FOR UPDATE OF p", userID)
}

func (db *repository) invalidProducts(userID int64) int64 {
	return db.count("SELECT count(*)"+lines+" AND (p.status<>'ON_SALE' OR p.stock<c.quantity)", userID)
}

func (db *repository) snapshot(userID int64) json.RawMessage {
	return db.list("SELECT c.id,c.product_id,c.quantity,c.version,p.price"+lines+" ORDER BY p.id", userID)
}

func (db *repository) clearConfirmation(token string) int64 {
	return db.exec("UPDATE web_session SET confirmation=NULL,confirmation_key=NULL,confirmed_until=NULL WHERE token=?", token)
}

func (db *repository) saveConfirmation(snapshot string, key string, token string) int64 {
	return db.exec("UPDATE web_session SET confirmation=?::jsonb,confirmation_key=?,confirmed_until=now()+interval '10 minutes' WHERE token=?", snapshot, key, token)
}

func (db *repository) subtotal(userID int64) json.RawMessage {
	return db.one("SELECT sum(p.price*c.quantity) amount"+lines, userID)
}

func (db *repository) matchesConfirmation(token string, key string, snapshot string) int64 {
	return db.count("SELECT count(*) FROM web_session WHERE token=? AND confirmation_key=? AND confirmed_until>clock_timestamp() AND confirmation=?::jsonb", token, key, snapshot)
}

func (db *repository) hasConfirmation(token string, key string) int64 {
	return db.count("SELECT count(*) FROM web_session WHERE token=? AND confirmation_key=?", token, key)
}

func (db *repository) insertOrder(dst *int64, no string, userID int64, name string, phone string, address string) bool {
	return db.scan(dst, "INSERT INTO sales_order(order_no,user_id,total_amount,receiver_name,receiver_phone,receiver_address) SELECT ?,?,sum(p.price*c.quantity),?,?,?"+lines+" RETURNING id", no, userID, name, phone, address, userID)
}

func (db *repository) insertItems(id int64, userID int64) int64 {
	return db.exec("INSERT INTO sales_order_item(order_id,product_id,sku_snapshot,product_name_snapshot,cover_image_snapshot,unit_price,quantity,line_amount) SELECT ?,p.id,p.sku,p.name,p.cover_image,p.price,c.quantity,p.price*c.quantity"+lines, id, userID)
}

func (db *repository) reserveStock(userID int64) int64 {
	return db.exec("UPDATE product p SET stock=p.stock-c.quantity,version=p.version+1 FROM cart_item c WHERE p.id=c.product_id AND c.user_id=? AND p.stock>=c.quantity", userID)
}

func (db *repository) clearCart(userID int64) int64 {
	return db.exec("DELETE FROM cart_item WHERE user_id=?", userID)
}

func (db *repository) lockOrder(dst *string, id int64, userID int64, admin bool) bool {
	return db.scan(dst, "SELECT status FROM sales_order WHERE id=? AND (user_id=? OR ?) FOR UPDATE", id, userID, admin)
}

func (db *repository) markPaid(paymentNo string, id int64) int64 {
	return db.exec("UPDATE sales_order SET status='PAID',payment_method='MOCK',payment_no=?,paid_at=clock_timestamp() WHERE id=?", paymentNo, id)
}

func (db *repository) lockReturns(dst *[]int64, id int64) bool {
	return db.scan(dst, "SELECT p.id FROM product p JOIN sales_order_item i ON i.product_id=p.id WHERE i.order_id=? ORDER BY p.id FOR UPDATE OF p", id)
}

func (db *repository) restoreStock(id int64) int64 {
	return db.exec("UPDATE product p SET stock=p.stock+i.quantity,version=p.version+1 FROM sales_order_item i WHERE i.product_id=p.id AND i.order_id=?", id)
}

func (db *repository) cancelOrder(id int64) int64 {
	return db.exec("UPDATE sales_order SET status='CANCELLED',cancelled_at=clock_timestamp() WHERE id=?", id)
}

func (db *repository) shipOrder(id int64) int64 {
	return db.exec("UPDATE sales_order SET status='SHIPPED',shipped_at=clock_timestamp() WHERE id=?", id)
}

func (db *repository) completeOrder(id int64) int64 {
	return db.exec("UPDATE sales_order SET status='COMPLETED',completed_at=clock_timestamp() WHERE id=?", id)
}

func (db *repository) repeatItems(dst *[]item, id int64) bool {
	return db.scan(dst, "SELECT product_id,quantity FROM sales_order_item WHERE order_id=? ORDER BY product_id", id)
}
