package main

import (
	"regexp"
	"strings"
	"time"

	"golang.org/x/crypto/bcrypt"
)

func prepareLogin(r *request) endpoint {
	var in struct{ Username, Password, TurnstileToken string }
	r.bind(&in)
	require(valid(in.Username, 50) && in.Password != "", 400, "请输入用户名和密码")
	action := "login"
	if r.role == "ADMIN" {
		action = "admin_login"
	}
	r.MustGet("challenge").(challenge).verify(r.Request.Context(), in.TurnstileToken, action)
	var user struct {
		ID        int64
		Hash      string
		UpdatedAt time.Time
	}
	r.scan(&user, "SELECT id,password_hash AS hash,updated_at FROM store_user WHERE lower(username)=lower(?) AND role=? AND status='ENABLED'", strings.TrimSpace(in.Username), r.role)
	require(user.ID > 0 && bcrypt.CompareHashAndPassword([]byte(user.Hash), []byte(in.Password)) == nil, 401, "账号或密码不正确")
	return func(r *request) any {
		// A password change or disable/re-enable during bcrypt invalidates this attempt.
		var locked int64
		require(r.scan(&locked, "SELECT id FROM store_user WHERE id=? AND updated_at=? AND role=? AND status='ENABLED' FOR UPDATE", user.ID, user.UpdatedAt, r.role), 401, "账号或密码不正确")
		return establish(r, locked)
	}
}

var usernamePattern = regexp.MustCompile(`^[A-Za-z0-9_]{3,32}$`)

func prepareRegistration(r *request) endpoint {
	var in struct{ Username, Password, Repeat, DisplayName, TurnstileToken string }
	r.bind(&in)
	in.Username = strings.TrimSpace(in.Username)
	in.DisplayName = strings.TrimSpace(in.DisplayName)
	require(usernamePattern.MatchString(in.Username), 400, "用户名须为 3–32 位字母、数字或下划线")
	if in.DisplayName == "" {
		in.DisplayName = in.Username
	}
	require(valid(in.DisplayName, 50), 400, "昵称最多 50 个字符")
	validatePassword(passwordInput{New: in.Password, Repeat: in.Repeat})
	r.MustGet("challenge").(challenge).verify(r.Request.Context(), in.TurnstileToken, "register")
	hash, err := bcrypt.GenerateFromPassword([]byte(in.Password), bcrypt.DefaultCost)
	check(err)
	return func(r *request) any {
		var id int64
		require(r.scan(&id, "INSERT INTO store_user(username,display_name,password_hash,role,status) VALUES(?,?,?,'CUSTOMER','ENABLED') ON CONFLICT DO NOTHING RETURNING id", in.Username, in.DisplayName, string(hash)), 409, "用户名已被使用，请换一个")
		return establish(r, id)
	}
}
func establish(r *request, userID int64) any {
	t := random()
	if r.uid > 0 {
		r.exec("DELETE FROM web_session WHERE token=?", r.token)
	}
	r.exec("DELETE FROM web_session WHERE expires_at<now()")
	r.exec("INSERT INTO web_session(token,user_id,auth_stamp,expires_at) SELECT ?,id,updated_at,now()+interval '8 hours' FROM store_user WHERE id=?", t, userID)
	r.setCookie(t, 28800)
	return nil
}
func session(r *request) any {
	site := r.MustGet("challenge").(challenge).Site
	if r.uid == 0 {
		return M{"siteKey": site, "user": nil, "quantity": 0}
	}
	return M{"siteKey": site, "user": r.one("SELECT id,username,display_name,role,email,phone FROM store_user WHERE id=?", r.uid), "quantity": r.count("SELECT coalesce(sum(quantity),0) FROM cart_item WHERE user_id=?", r.uid)}
}
