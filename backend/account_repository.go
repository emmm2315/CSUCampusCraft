package main

func (db *repository) updateProfile(name string, email string, tel string, uid int64) int64 {
	return db.exec("UPDATE store_user SET display_name=?,email=?,phone=? WHERE id=? AND (display_name,coalesce(email,''),coalesce(phone,'')) IS DISTINCT FROM (?,?,?)", name, email, tel, uid, name, email, tel)
}

func (db *repository) renewSession(uid int64, token string) int64 {
	return db.exec("UPDATE web_session SET auth_stamp=(SELECT updated_at FROM store_user WHERE id=?) WHERE token=?", uid, token)
}

func (db *repository) readHash(old *string, uid int64) bool {
	return db.scan(old, "SELECT password_hash FROM store_user WHERE id=?", uid)
}

func (db *repository) updateHash(hashText string, uid int64) int64 {
	return db.exec("UPDATE store_user SET password_hash=? WHERE id=?", hashText, uid)
}

func (db *repository) revokeSessions(uid int64) int64 {
	return db.exec("DELETE FROM web_session WHERE user_id=?", uid)
}

func (db *repository) addressCount(uid int64) int64 {
	return db.count("SELECT count(*) FROM user_address WHERE user_id=?", uid)
}

func (db *repository) clearDefault(uid int64) int64 {
	return db.exec("UPDATE user_address SET is_default=0 WHERE user_id=? AND is_default=1", uid)
}

func (db *repository) insertAddress(uid int64, label string, name string, phone string, address string, flag int) int64 {
	return db.exec("INSERT INTO user_address(user_id,label,receiver_name,receiver_phone,receiver_address,is_default) VALUES(?,?,?,?,?,?)", uid, label, name, phone, address, flag)
}

func (db *repository) deleteAddress(uid int64, id int64) int64 {
	return db.exec("DELETE FROM user_address WHERE user_id=? AND id=?", uid, id)
}

func (db *repository) chooseDefault(uid int64) int64 {
	return db.exec("UPDATE user_address SET is_default=1 WHERE id=(SELECT min(id) FROM user_address WHERE user_id=?) AND NOT EXISTS(SELECT 1 FROM user_address WHERE user_id=? AND is_default=1)", uid, uid)
}

func (db *repository) makeDefault(id int64, uid int64) int64 {
	return db.exec("UPDATE user_address SET is_default=1 WHERE id=? AND user_id=?", id, uid)
}

func (db *repository) reviewStatus(state *string, id int64, uid int64) bool {
	return db.scan(state, "SELECT o.status FROM sales_order o JOIN sales_order_item i ON i.order_id=o.id WHERE i.id=? AND o.user_id=?", id, uid)
}

func (db *repository) insertReview(uid int64, rating int, content string, id int64) int64 {
	return db.exec("INSERT INTO product_review(order_id,order_item_id,user_id,product_id,rating,content) SELECT order_id,id,?,product_id,?,? FROM sales_order_item WHERE id=?", uid, rating, content, id)
}
