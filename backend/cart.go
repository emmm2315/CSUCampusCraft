package main

import "encoding/json"

type edit struct {
	ProductID int64
	Quantity  int
	Version   *int64
}
type item struct {
	ID, ProductID, Version int64
	Quantity               int
}

func add(r *request, pid int64, n int, partial bool) int {
	var stock int
	ok := r.scan(&stock, "SELECT stock FROM product WHERE id=? AND status='ON_SALE' FOR UPDATE", pid)
	if partial && !ok {
		return 0
	}
	require(ok, 404, "商品不存在或已下架")
	var old item
	r.scan(&old, "SELECT * FROM cart_item WHERE user_id=? AND product_id=?", r.uid, pid)
	room := min(stock, 99) - old.Quantity
	if old.ID == 0 && r.count("SELECT count(*) FROM cart_item WHERE user_id=?", r.uid) >= 20 {
		room = 0
	}
	if partial {
		n = min(n, room)
		if n <= 0 {
			return 0
		}
	}
	require(n <= room, 409, "库存不足或超出购物车上限")
	r.exec("INSERT INTO cart_item(user_id,product_id,quantity) VALUES(?,?,?) ON CONFLICT(user_id,product_id) DO UPDATE SET quantity=cart_item.quantity+excluded.quantity,version=cart_item.version+1", r.uid, pid, n)
	return n
}
func editCart(remove bool) endpoint {
	return func(r *request) any {
		var in edit
		r.bind(&in)
		require(in.Version != nil && *in.Version >= 0 && (remove || in.Quantity >= 1 && in.Quantity <= 99), 400, "请检查数量和版本")
		var row struct {
			UserID, ProductID, Version int64
			Quantity                   int
		}
		require(r.scan(&row, "SELECT * FROM cart_item WHERE id=?", r.id()), 404, "条目已移除")
		require(row.UserID == r.uid, 403, "无权操作此条目")
		require(row.Version == *in.Version, 409, "购物车已变化，请刷新")
		if remove {
			r.exec("DELETE FROM cart_item WHERE id=? AND user_id=? AND version=?", r.id(), r.uid, row.Version)
			return nil
		}
		var stock int
		require(r.scan(&stock, "SELECT stock FROM product WHERE id=? AND status='ON_SALE' FOR UPDATE", row.ProductID) && stock >= in.Quantity, 409, "商品已下架或库存不足")
		if row.Quantity != in.Quantity {
			require(r.exec("UPDATE cart_item SET quantity=?,version=version+1 WHERE id=? AND user_id=? AND version=?", in.Quantity, r.id(), r.uid, row.Version) == 1, 409, "购物车已变化")
		}
		return nil
	}
}

const lines = " FROM cart_item c JOIN product p ON p.id=c.product_id WHERE c.user_id=?"

func basket(r *request) json.RawMessage {
	return r.list("SELECT c.*,p.name,p.sku,p.cover_image,p.price,p.stock,p.status,p.price*c.quantity subtotal,CASE WHEN p.status<>'ON_SALE' THEN '已下架' WHEN p.stock=0 THEN '已售罄' WHEN p.stock<c.quantity THEN '超出库存' ELSE '' END reason"+lines+" ORDER BY c.id", r.uid)
}
func (a routes) cart() {
	a.get("/cart", func(r *request) any { return basket(r) })
	a.post("/cart", func(r *request) any {
		var in edit
		r.bind(&in)
		require(in.ProductID > 0 && in.Quantity > 0 && in.Quantity <= 99, 400, "每件商品可加购 1–99 件")
		add(r, in.ProductID, in.Quantity, false)
		return nil
	})
	a.post("/cart/:id", editCart(false))
	a.post("/cart/:id/remove", editCart(true))
}
