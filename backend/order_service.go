package main

import "encoding/json"

func lockBasket(r *service) json.RawMessage {
	var ids []int64
	r.lockProducts(&ids, r.uid)
	if len(ids) == 0 || r.invalidProducts(r.uid) > 0 {
		return nil
	}
	return r.snapshot(r.uid)
}

// Return a conflict after committing only the invalidation, before any order writes.
func discard(r *service) failure {
	r.clearConfirmation(r.token)
	return failure{409, "购物车或商品已变化，请重新确认"}
}
func confirm(r *service) any {
	snap := lockBasket(r)
	if snap == nil {
		return discard(r)
	}
	key := random()
	r.saveConfirmation(string(snap), key, r.token)
	return M{"key": key, "items": basket(r), "total": r.subtotal(r.uid)}
}

type submission struct {
	Shipping
	Key string
}

func submitOrder(r *service, in submission) any {
	in.validate()
	snap := lockBasket(r)
	if snap == nil {
		return discard(r)
	}
	if r.matchesConfirmation(r.token, in.Key, string(snap)) != 1 {
		if r.hasConfirmation(r.token, in.Key) == 1 {
			return discard(r)
		}
		panic(failure{409, "请使用最新的结算确认"})
	}
	no := "CC" + random()[:24]
	var id int64
	r.insertOrder(&id, no, r.uid, in.Name, in.Phone, in.Address)
	n := r.insertItems(id, r.uid)
	require(n > 0 && r.reserveStock(r.uid) == n, 409, "库存变化")
	require(r.clearCart(r.uid) == n, 409, "购物车已变化")
	r.clearConfirmation(r.token)
	return M{"id": id, "order_no": no}
}
func changeState(r *service, id int64, action string) any {
	var status string
	require(r.lockOrder(&status, id, r.uid, r.role == "ADMIN"), 404, "订单不存在")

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
		r.markPaid("MOCK-"+random()[:24], id)
	case "fail":
		require(status == "PENDING_PAYMENT", 409, "当前状态无法模拟失败")
		return M{"message": "模拟支付失败，订单仍待支付"}
	case "cancel":
		if status == "CANCELLED" {
			return nil
		}
		require(status == "PENDING_PAYMENT", 409, "仅待支付订单可以取消")
		var ids []int64
		r.lockReturns(&ids, id)
		require(len(ids) > 0 && r.restoreStock(id) == int64(len(ids)), 409, "返库失败")
		r.cancelOrder(id)
	case "ship":
		if status == "SHIPPED" || status == "COMPLETED" {
			return nil
		}
		require(status == "PAID", 409, "订单尚未付款")
		r.shipOrder(id)
	case "complete":
		if status == "COMPLETED" {
			return nil
		}
		require(status == "SHIPPED", 409, "尚未发货")
		r.completeOrder(id)
	case "repeat":
		var rows []item
		r.repeatItems(&rows, id)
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
