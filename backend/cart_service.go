package main

// The authenticated actor and transaction are scoped to one operation.
type service struct {
	*repository
	uid         int64
	token, role string
}

func add(r *service, pid int64, n int, partial bool) int {
	var stock int
	ok := r.lockStock(&stock, pid)
	if partial && !ok {
		return 0
	}
	require(ok, 404, "商品不存在或已下架")
	var old item
	r.findLine(&old, r.uid, pid)
	room := min(stock, 99) - old.Quantity
	if old.ID == 0 && r.countKinds(r.uid) >= 20 {
		room = 0
	}
	if partial {
		n = min(n, room)
		if n <= 0 {
			return 0
		}
	}
	require(n <= room, 409, "库存不足或超出购物车上限")
	r.mergeLine(r.uid, pid, n)
	return n
}
func changeLine(r *service, id int64, in edit, remove bool) {
	require(in.Version != nil && *in.Version >= 0 && (remove || in.Quantity >= 1 && in.Quantity <= 99), 400, "请检查数量和版本")
	var row cartRecord
	require(r.lookupLine(&row, id), 404, "条目已移除")
	require(row.UserID == r.uid, 403, "无权操作此条目")
	require(row.Version == *in.Version, 409, "购物车已变化，请刷新")
	if remove {
		require(r.deleteLine(id, r.uid, row.Version) == 1, 409, "购物车已变化")
		return
	}
	var stock int
	require(r.lockStock(&stock, row.ProductID) && stock >= in.Quantity, 409, "商品已下架或库存不足")
	if row.Quantity != in.Quantity {
		require(r.updateLine(in.Quantity, id, r.uid, row.Version) == 1, 409, "购物车已变化")
	}
}
