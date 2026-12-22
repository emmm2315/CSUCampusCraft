package main

import (
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"log"
	"net/http"
	"os"
	"strconv"
	"strings"
	"unicode/utf8"

	"github.com/gin-gonic/gin"
	"github.com/jackc/pgx/v5/pgconn"
	"golang.org/x/crypto/bcrypt"
	"gorm.io/driver/postgres"
	"gorm.io/gorm"
	"gorm.io/gorm/logger"
)

type M = map[string]any
type failure struct {
	status int
	text   string
}

func require(ok bool, status int, msg string) {
	if !ok {
		panic(failure{status, msg})
	}
}
func check(err error) {
	if err != nil {
		panic(err)
	}
}
func random() string {
	b := make([]byte, 32)
	_, err := rand.Read(b)
	check(err)
	return hex.EncodeToString(b)
}
func valid(s string, n int) bool { return strings.TrimSpace(s) != "" && utf8.RuneCountInString(s) <= n }
func number(s string) int64 {
	v, e := strconv.ParseInt(s, 10, 64)
	require(e == nil && v > 0, 400, "编号无效")
	return v
}

type request struct {
	*gin.Context
	db                  *gorm.DB
	uid                 int64
	token, role, cookie string
}

func (r *request) id() int64 { return number(r.Param("id")) }
func (r *request) bind(v any) {
	require(r.ShouldBindJSON(v) == nil, 400, "请检查提交的字段类型")
}
func (r *request) exec(q string, args ...any) int64 {
	res := r.db.Exec(q, args...)
	check(res.Error)
	return res.RowsAffected
}
func (r *request) scan(v any, q string, args ...any) bool {
	res := r.db.Raw(q, args...).Scan(v)
	check(res.Error)
	return res.RowsAffected > 0
}
func (r *request) count(q string, args ...any) int64 { var n int64; r.scan(&n, q, args...); return n }
func (r *request) list(q string, args ...any) json.RawMessage {
	var s string
	r.scan(&s, "SELECT coalesce(json_agg(t),'[]')::text FROM ("+q+") t", args...)
	return json.RawMessage(s)
}
func (r *request) one(q string, args ...any) json.RawMessage {
	var s string
	require(r.scan(&s, "SELECT row_to_json(t)::text FROM ("+q+") t", args...), 404, "记录不存在")
	return json.RawMessage(s)
}

type endpoint func(*request) any

func wrap(db *gorm.DB, role string, private bool, fn endpoint) gin.HandlerFunc {
	return func(c *gin.Context) {
		c.Header("Cache-Control", "no-store")
		defer func() {
			if v := recover(); v != nil {
				f, ok := v.(failure)
				if !ok {
					f = failure{500, "服务暂时不可用"}
					var pg *pgconn.PgError
					if e, isErr := v.(error); isErr && errors.As(e, &pg) {
						switch pg.Code {
						case "23505", "23503", "40001", "40P01", "22003":
							f = failure{409, "数据冲突，请刷新后重试"}
						case "23514", "22001", "22P02", "23502":
							f = failure{400, "输入超出允许范围"}
						default:
							log.Print("database error ", pg.Code)
						}
					} else {
						log.Printf("handler failure %T", v)
					}
				}
				c.JSON(f.status, M{"error": f.text})
			}
		}()
		write := c.Request.Method != "GET"
		// Only same-origin clients may send this header. No cross-origin preflight is enabled.
		if write {
			require(c.GetHeader("X-Campus-Request") == "1" && c.GetHeader("Sec-Fetch-Site") != "cross-site", 403, "请从本站提交")
			c.Request.Body = http.MaxBytesReader(c.Writer, c.Request.Body, 65536)
		}
		r := &request{Context: c, role: role, cookie: "craft_" + role}
		r.token, _ = c.Cookie(r.cookie)
		var out any
		err := db.WithContext(c.Request.Context()).Transaction(func(tx *gorm.DB) error {
			r.db = tx
			if r.token != "" {
				q := "SELECT u.id FROM store_user u JOIN web_session s ON s.user_id=u.id WHERE s.token=? AND s.expires_at>now() AND u.updated_at=s.auth_stamp AND u.status='ENABLED' AND u.role=?"
				if write {
					q += " FOR UPDATE OF u,s"
				}
				r.scan(&r.uid, q, r.token, role)
			}
			require(!private || r.uid > 0, 401, "请重新登录")
			out = fn(r)
			return nil
		})
		check(err)
		if out == nil {
			out = M{"ok": true}
		}
		if f, ok := out.(failure); ok {
			c.JSON(f.status, M{"error": f.text})
			return
		}
		c.JSON(200, out)
	}
}
func (r *request) setCookie(token string, seconds int) {
	r.SetSameSite(http.SameSiteStrictMode)
	r.SetCookie(r.cookie, token, seconds, "/", "", os.Getenv("COOKIE_SECURE") == "1", true)
}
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

type routes struct {
	db *gorm.DB
	e  *gin.Engine
}

func (a routes) route(method, path string, private bool, f endpoint) {
	role := "CUSTOMER"
	if strings.HasPrefix(path, "/admin/") {
		role = "ADMIN"
	}
	a.e.Handle(method, "/api/v1"+path, wrap(a.db, role, private, f))
}
func (a routes) get(path string, f endpoint)  { a.route("GET", path, true, f) }
func (a routes) post(path string, f endpoint) { a.route("POST", path, true, f) }
func router(db *gorm.DB) *gin.Engine {
	a := routes{db, gin.New()}
	a.e.SetTrustedProxies(nil)
	for _, p := range []string{"", "/admin"} {
		a.route("GET", p+"/session", false, session)
		a.route("POST", p+"/login", false, login)
		a.post(p+"/logout", func(r *request) any {
			r.exec("DELETE FROM web_session WHERE token=?", r.token)
			r.setCookie("", -1)
			return nil
		})
	}
	a.catalog()
	a.cart()
	a.orders()
	a.account()
	a.admin()
	return a.e
}
func openDB(dsn string) *gorm.DB {
	if dsn == "" {
		log.Fatal("DATABASE_URL is required")
	}
	db, err := gorm.Open(postgres.Open(dsn), &gorm.Config{Logger: logger.Default.LogMode(logger.Silent)})
	check(err)
	return db
}
func main() {
	gin.SetMode(gin.ReleaseMode)
	addr := os.Getenv("LISTEN_ADDR")
	if addr == "" {
		addr = "127.0.0.1:8090"
	}
	log.Fatal(router(openDB(os.Getenv("DATABASE_URL"))).Run(addr))
}
