package main

import (
	"golang.org/x/crypto/bcrypt"
	"net/mail"
	"regexp"
	"strings"
	"unicode"
)

var phone = regexp.MustCompile(`^[+0-9() -]{5,30}$`)

type profileInput struct{ Name, Email, Phone string }

func applyProfile(r *service, in profileInput) any {
	name, email, tel := strings.TrimSpace(in.Name), strings.TrimSpace(in.Email), strings.TrimSpace(in.Phone)
	addr, e := mail.ParseAddress(email)
	require(valid(name, 50) && (email == "" || valid(email, 100) && e == nil && addr.Address == email) && (tel == "" || phone.MatchString(tel)), 400, "请检查昵称、电子邮箱和电话")
	r.updateProfile(name, email, tel, r.uid)
	r.renewSession(r.uid, r.token)
	return nil
}

type passwordInput struct{ Old, New, Repeat string }

func validatePassword(in passwordInput) {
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
}
func applyPassword(r *service, in passwordInput) any {
	validatePassword(in)
	var old string
	r.readHash(&old, r.uid)
	require(bcrypt.CompareHashAndPassword([]byte(old), []byte(in.Old)) == nil, 400, "原密码错误")
	hash, e := bcrypt.GenerateFromPassword([]byte(in.New), bcrypt.DefaultCost)
	check(e)
	hashText := string(hash)
	r.updateHash(hashText, r.uid)
	r.revokeSessions(r.uid)

	return nil
}

type saveAddressInput struct {
	Shipping
	Label   string
	Default bool
}

func applySaveAddress(r *service, in saveAddressInput) any {
	in.validate()
	in.Label = strings.TrimSpace(in.Label)
	if in.Label == "" {
		in.Label = "校园常用"
	}
	require(valid(in.Label, 20) && phone.MatchString(in.Phone), 400, "请检查地址标签和联系电话")
	n := r.addressCount(r.uid)
	require(n < 10, 409, "最多保存 10 条地址")
	flag := 0
	if n == 0 || in.Default {
		flag = 1
		r.clearDefault(r.uid)
	}
	r.insertAddress(r.uid, in.Label, in.Name, in.Phone, in.Address, flag)
	return nil
}
func applyAddressAction(r *service, id int64, action string) any {
	if action == "remove" {
		require(r.deleteAddress(r.uid, id) == 1, 404, "地址不存在")
		r.chooseDefault(r.uid)
	} else {
		require(action == "default", 404, "未知操作")
		r.clearDefault(r.uid)
		require(r.makeDefault(id, r.uid) == 1, 404, "地址不存在")
	}
	return nil
}

type reviewInput struct {
	Rating  int
	Content string
}

func applyReview(r *service, in reviewInput, id int64) any {
	require(in.Rating >= 1 && in.Rating <= 5 && valid(in.Content, 500), 400, "请填写 1–5 星及评价内容")
	var state string
	require(r.reviewStatus(&state, id, r.uid), 404, "明细不存在")
	require(state == "COMPLETED", 409, "请先确认收货")
	content := strings.TrimSpace(in.Content)
	r.insertReview(r.uid, in.Rating, content, id)
	return nil
}
