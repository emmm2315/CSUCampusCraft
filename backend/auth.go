package main

import (
	"golang.org/x/crypto/bcrypt"
	"strings"
)

func login(r *request) any {
	var in struct{ Username, Password string }
	r.bind(&in)
	require(valid(in.Username, 50) && in.Password != "", 400, "请输入用户名和密码")
	var user struct {
		ID   int64
		Hash string
	}
	r.scan(&user, "SELECT id,password_hash AS hash FROM store_user WHERE lower(username)=lower(?) AND role=? AND status='ENABLED' FOR UPDATE", strings.TrimSpace(in.Username), r.role)
	require(user.ID > 0 && bcrypt.CompareHashAndPassword([]byte(user.Hash), []byte(in.Password)) == nil, 401, "账号或密码不正确")
	t := random()
	if r.uid > 0 {
		r.exec("DELETE FROM web_session WHERE token=?", r.token)
	}
	r.exec("DELETE FROM web_session WHERE expires_at<now()")
	r.exec("INSERT INTO web_session(token,user_id,auth_stamp,expires_at) SELECT ?,id,updated_at,now()+interval '8 hours' FROM store_user WHERE id=?", t, user.ID)
	r.setCookie(t, 28800)
	return nil
}
func session(r *request) any {
	if r.uid == 0 {
		return M{"user": nil, "quantity": 0}
	}
	return M{"user": r.one("SELECT id,username,display_name,role,email,phone FROM store_user WHERE id=?", r.uid), "quantity": r.count("SELECT coalesce(sum(quantity),0) FROM cart_item WHERE user_id=?", r.uid)}
}
