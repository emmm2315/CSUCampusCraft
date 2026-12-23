package main

type cartRecord struct {
	UserID, ProductID, Version int64
	Quantity                   int
}

func (db *repository) lockStock(dst *int, pid int64) bool {
	return db.scan(dst, "SELECT stock FROM product WHERE id=? AND status='ON_SALE' FOR UPDATE", pid)
}

func (db *repository) findLine(dst *item, userID int64, pid int64) bool {
	return db.scan(dst, "SELECT * FROM cart_item WHERE user_id=? AND product_id=?", userID, pid)
}

func (db *repository) countKinds(userID int64) int64 {
	return db.count("SELECT count(*) FROM cart_item WHERE user_id=?", userID)
}

func (db *repository) mergeLine(userID int64, pid int64, n int) int64 {
	return db.exec("INSERT INTO cart_item(user_id,product_id,quantity) VALUES(?,?,?) ON CONFLICT(user_id,product_id) DO UPDATE SET quantity=cart_item.quantity+excluded.quantity,version=cart_item.version+1", userID, pid, n)
}

func (db *repository) lookupLine(dst *cartRecord, id int64) bool {
	return db.scan(dst, "SELECT * FROM cart_item WHERE id=?", id)
}

func (db *repository) deleteLine(id int64, userID int64, version int64) int64 {
	return db.exec("DELETE FROM cart_item WHERE id=? AND user_id=? AND version=?", id, userID, version)
}

func (db *repository) updateLine(quantity int, id int64, userID int64, version int64) int64 {
	return db.exec("UPDATE cart_item SET quantity=?,version=version+1 WHERE id=? AND user_id=? AND version=?", quantity, id, userID, version)
}
