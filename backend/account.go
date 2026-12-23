package main

func addresses(r *request) any {
	return r.list("SELECT * FROM user_address WHERE user_id=? ORDER BY is_default DESC,id", r.uid)
}
func profile(r *request) any {
	var in profileInput
	r.bind(&in)
	return applyProfile(r.service, in)
}
func password(r *request) any {
	var in passwordInput
	r.bind(&in)
	result := applyPassword(r.service, in)
	r.setCookie("", -1)
	return result
}
func saveAddress(r *request) any {
	var in saveAddressInput
	r.bind(&in)
	return applySaveAddress(r.service, in)
}
func addressAction(r *request) any {
	return applyAddressAction(r.service, r.id(), r.Param("action"))
}
func review(r *request) any {
	var in reviewInput
	r.bind(&in)
	return applyReview(r.service, in, r.id())
}
func (a routes) account() {
	a.post("/profile", profile)
	a.post("/password", password)
	a.get("/addresses", addresses)
	a.post("/addresses", saveAddress)
	a.post("/addresses/:id/:action", addressAction)
	a.post("/reviews/:id", review)
}
