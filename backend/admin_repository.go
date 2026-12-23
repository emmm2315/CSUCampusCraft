package main

func (db *repository) deleteCategory(id int64) int64 {
	return db.exec("DELETE FROM category WHERE id=?", id)
}

func (db *repository) renameCategory(name string, sort int, id int64) int64 {
	return db.exec("UPDATE category SET name=?,sort_order=? WHERE id=?", name, sort, id)
}

func (db *repository) parentCode(code *string, parent int64) bool {
	return db.scan(code, "SELECT code FROM category WHERE id=? AND parent_id IS NULL FOR UPDATE", parent)
}

func (db *repository) createCategory(name string, code string, parent int64, sort int) int64 {
	return db.exec("INSERT INTO category(name,code,parent_id,sort_order) VALUES(?,?,NULLIF(?::bigint,0),?)", name, code, parent, sort)
}

func (db *repository) validCategory(category int64) int64 {
	return db.count("SELECT count(*) FROM category WHERE id=? AND parent_id IS NOT NULL", category)
}

func (db *repository) insertProduct(sku string, category int64, name string, summary string, description string, cover string, price string, stock int, sort int) int64 {
	return db.exec("INSERT INTO product(sku,category_id,name,summary,description,cover_image,price,stock,sort_order) VALUES(?,?,?,?,?,?,?,?,?)", sku, category, name, summary, description, cover, price, stock, sort)
}

func (db *repository) updateProduct(category int64, name string, summary string, description string, cover string, price string, sort int, id int64) int64 {
	return db.exec("UPDATE product SET category_id=?,name=?,summary=?,description=?,cover_image=?,price=?,sort_order=?,version=version+1 WHERE id=? AND (category_id,name,coalesce(summary,''),coalesce(description,''),cover_image,price,sort_order) IS DISTINCT FROM (?::bigint,?,?,?, ?,?::numeric,?::integer)", category, name, summary, description, cover, price, sort, id, category, name, summary, description, cover, price, sort)
}

func (db *repository) productVersion(version *int64, id int64) bool {
	return db.scan(version, "SELECT version FROM product WHERE id=? FOR UPDATE", id)
}

func (db *repository) restock(quantity int, id int64) int64 {
	return db.exec("UPDATE product SET stock=stock+?,version=version+1 WHERE id=?", quantity, id)
}

func (db *repository) changeProductStatus(status string, id int64) int64 {
	return db.exec("UPDATE product SET status=?,version=version+1 WHERE id=? AND status<>?", status, id, status)
}

func (db *repository) imageBelongs(imageID int64, id int64) int64 {
	return db.count("SELECT count(*) FROM product_image WHERE id=? AND product_id=?", imageID, id)
}

func (db *repository) removeImage(id int64, imageID int64) int64 {
	return db.exec("DELETE FROM product_image WHERE product_id=? AND id=?", id, imageID)
}

func (db *repository) insertImage(id int64, path string, alt string, sort int) int64 {
	return db.exec("INSERT INTO product_image(product_id,image_path,alt_text,sort_order) VALUES(?,?,?,?)", id, path, alt, sort)
}

func (db *repository) editImage(path string, alt string, sort int, imageID int64) int64 {
	return db.exec("UPDATE product_image SET image_path=?,alt_text=?,sort_order=? WHERE id=? AND (image_path,coalesce(alt_text,''),sort_order) IS DISTINCT FROM (?,?,?::integer)", path, alt, sort, imageID, path, alt, sort)
}

func (db *repository) bumpProduct(id int64) int64 {
	return db.exec("UPDATE product SET version=version+1 WHERE id=?", id)
}
