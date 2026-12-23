package main

type edit struct {
	ProductID int64
	Quantity  int
	Version   *int64
}
type item struct {
	ID, ProductID, Version int64
	Quantity               int
}

func editCart(remove bool) endpoint {
	return func(r *request) any {
		var in edit
		r.bind(&in)
		changeLine(r.service, r.id(), in, remove)
		return nil
	}
}
func (a routes) cart() {
	a.get("/cart", func(r *request) any { return basket(r.service) })
	a.post("/cart", func(r *request) any {
		var in edit
		r.bind(&in)
		require(in.ProductID > 0 && in.Quantity > 0 && in.Quantity <= 99, 400, "每件商品可加购 1–99 件")
		add(r.service, in.ProductID, in.Quantity, false)
		return nil
	})
	a.post("/cart/:id", editCart(false))
	a.post("/cart/:id/remove", editCart(true))
}
