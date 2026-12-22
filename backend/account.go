package main

import (
	"golang.org/x/crypto/bcrypt"
	"net/mail"
	"regexp"
	"strings"
	"unicode"
)

var phone = regexp.MustCompile(`^[+0-9() -]{5,30}$`)

func profile(r *request) any {
	var in struct{ Name, Email, Phone string }
	r.bind(&in)
	name, email, tel := strings.TrimSpace(in.Name), strings.TrimSpace(in.Email), strings.TrimSpace(in.Phone)
	addr, e := mail.ParseAddress(email)
	require(valid(name, 50) && (email == "" || valid(email, 100) && e == nil && addr.Address == email) && (tel == "" || phone.MatchString(tel)), 400, "请检查昵称、电子邮箱和电话")
	r.exec("UPDATE store_user SET display_name=?,email=?,phone=? WHERE id=? AND (display_name,coalesce(email,''),coalesce(phone,'')) IS DISTINCT FROM (?,?,?)", name, email, tel, r.uid, name, email, tel)
	r.exec("UPDATE web_session SET auth_stamp=(SELECT updated_at FROM store_user WHERE id=?) WHERE token=?", r.uid, r.token)
	return nil
}
func password(r *request) any {
	var in struct{ Old, New, Repeat string }
	r.bind(&in)
	kinds := map[string]bool{}
	for _, v := range in.New {
		switch {
		case unicode.IsLetter(v):
			kinds["letter"] = true
		case unicode.IsDigit(v):
			kinds["number"] = true
		case unicode.IsSpace(v):
			panic(failure{400, "密码不能含空白"})
		default:
			kinds["symbol"] = true
		}
	}
	require(len(kinds) >= 2 && len([]rune(in.New)) >= 8 && valid(in.New, 32) && len(in.New) <= 72 && in.New == in.Repeat && in.Old != in.New, 400, "请核对新密码和确认密码")
	var old string
	r.scan(&old, "SELECT password_hash FROM store_user WHERE id=?", r.uid)
	require(bcrypt.CompareHashAndPassword([]byte(old), []byte(in.Old)) == nil, 400, "原密码错误")
	hash, e := bcrypt.GenerateFromPassword([]byte(in.New), bcrypt.DefaultCost)
	check(e)
	r.exec("UPDATE store_user SET password_hash=? WHERE id=?", string(hash), r.uid)
	r.exec("DELETE FROM web_session WHERE user_id=?", r.uid)
	r.setCookie("", -1)
	return nil
}
func addresses(r *request) any {
	return r.list("SELECT * FROM user_address WHERE user_id=? ORDER BY is_default DESC,id", r.uid)
}
func saveAddress(r *request) any {
	var in struct {
		Shipping
		Label   string
		Default bool
	}
	r.bind(&in)
	in.validate()
	in.Label = strings.TrimSpace(in.Label)
	if in.Label == "" {
		in.Label = "校园常用"
	}
	require(valid(in.Label, 20) && phone.MatchString(in.Phone), 400, "请检查地址标签和联系电话")
	n := r.count("SELECT count(*) FROM user_address WHERE user_id=?", r.uid)
	require(n < 10, 409, "最多保存 10 条地址")
	flag := 0
	if n == 0 || in.Default {
		flag = 1
		r.exec("UPDATE user_address SET is_default=0 WHERE user_id=? AND is_default=1", r.uid)
	}
	r.exec("INSERT INTO user_address(user_id,label,receiver_name,receiver_phone,receiver_address,is_default) VALUES(?,?,?,?,?,?)", r.uid, in.Label, in.Name, in.Phone, in.Address, flag)
	return nil
}
func addressAction(r *request) any {
	id := r.id()
	if r.Param("action") == "remove" {
		require(r.exec("DELETE FROM user_address WHERE user_id=? AND id=?", r.uid, id) == 1, 404, "地址不存在")
		r.exec("UPDATE user_address SET is_default=1 WHERE id=(SELECT min(id) FROM user_address WHERE user_id=?) AND NOT EXISTS(SELECT 1 FROM user_address WHERE user_id=? AND is_default=1)", r.uid, r.uid)
	} else {
		require(r.Param("action") == "default", 404, "未知操作")
		r.exec("UPDATE user_address SET is_default=0 WHERE user_id=? AND is_default=1", r.uid)
		require(r.exec("UPDATE user_address SET is_default=1 WHERE id=? AND user_id=?", id, r.uid) == 1, 404, "地址不存在")
	}
	return nil
}
func review(r *request) any {
	var in struct {
		Rating  int
		Content string
	}
	r.bind(&in)
	require(in.Rating >= 1 && in.Rating <= 5 && valid(in.Content, 500), 400, "请填写 1–5 星及评价内容")
	var state string
	require(r.scan(&state, "SELECT o.status FROM sales_order o JOIN sales_order_item i ON i.order_id=o.id WHERE i.id=? AND o.user_id=?", r.id(), r.uid), 404, "明细不存在")
	require(state == "COMPLETED", 409, "请先确认收货")
	r.exec("INSERT INTO product_review(order_id,order_item_id,user_id,product_id,rating,content) SELECT order_id,id,?,product_id,?,? FROM sales_order_item WHERE id=?", r.uid, in.Rating, strings.TrimSpace(in.Content), r.id())
	return nil
}
func (a routes) account() {
	a.post("/profile", profile)
	a.post("/password", password)
	a.get("/addresses", addresses)
	a.post("/addresses", saveAddress)
	a.post("/addresses/:id/:action", addressAction)
	a.post("/reviews/:id", review)
}
