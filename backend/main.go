package main

import (
	"crypto/rand"
	"encoding/hex"

	"errors"
	"log/slog"
	"net/http"
	"os"
	"strconv"
	"strings"
	"unicode/utf8"

	"github.com/gin-gonic/gin"
	"github.com/jackc/pgx/v5/pgconn"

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
	*service
	cookie        string
	pendingCookie *cookieChange
}

func (r *request) id() int64 { return number(r.Param("id")) }
func (r *request) bind(v any) {
	require(r.ShouldBindJSON(v) == nil, 400, "请检查提交的字段类型")
}

type endpoint func(*request) any

// Prepare credentials and contact external services before taking a connection.
// The returned handler still runs inside the normal session transaction.
type prepareEndpoint func(*request) endpoint

func wrap(db *gorm.DB, role string, private bool, prepare prepareEndpoint) gin.HandlerFunc {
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
							slog.Error("database", "sqlstate", pg.Code, "request_id", c.Writer.Header().Get("X-Request-ID"))
						}
					} else {
						slog.Error("handler failure", "request_id", c.Writer.Header().Get("X-Request-ID"))
					}
				}
				report(c, f)
			}
		}()
		write := c.Request.Method != "GET"
		// Only same-origin clients may send this header. No cross-origin preflight is enabled.
		if write {
			require(c.GetHeader("X-Campus-Request") == "1" && c.GetHeader("Sec-Fetch-Site") != "cross-site", 403, "请从本站提交")
			c.Request.Body = http.MaxBytesReader(c.Writer, c.Request.Body, 65536)
		}
		r := &request{Context: c, service: &service{role: role}, cookie: "craft_" + role}
		r.token, _ = c.Cookie(r.cookie)
		// A non-transactional lookup releases its connection before CPU-bound checks.
		conn := db.WithContext(c.Request.Context())
		r.repository = &repository{db: conn}
		fn := prepare(r)
		var out any
		err := conn.Transaction(func(tx *gorm.DB) error {
			r.repository = &repository{db: tx}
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
		if cookie := r.pendingCookie; cookie != nil {
			r.sendCookie(cookie.token, cookie.seconds)
		}
		if out == nil {
			out = M{"ok": true}
		}
		if f, ok := out.(failure); ok {
			report(c, f)
			return
		}
		c.JSON(200, out)
	}
}

type cookieChange struct {
	token   string
	seconds int
}

func (r *request) setCookie(token string, seconds int) {
	r.pendingCookie = &cookieChange{token, seconds}
}
func (r *request) sendCookie(token string, seconds int) {
	r.SetSameSite(http.SameSiteStrictMode)
	r.SetCookie(r.cookie, token, seconds, "/", "", r.GetBool("secureCookie"), true)
}

type routes struct {
	db *gorm.DB
	e  *gin.Engine
}

func (a routes) route(method, path string, private bool, f endpoint) {
	a.preparedRoute(method, path, private, func(*request) endpoint { return f })
}
func (a routes) preparedRoute(method, path string, private bool, prepare prepareEndpoint) {
	role := "CUSTOMER"
	if strings.HasPrefix(path, "/admin/") {
		role = "ADMIN"
	}
	a.e.Handle(method, "/api/v1"+path, wrap(a.db, role, private, prepare))
}
func (a routes) get(path string, f endpoint)  { a.route("GET", path, true, f) }
func (a routes) post(path string, f endpoint) { a.route("POST", path, true, f) }
func router(db *gorm.DB) *gin.Engine          { return newRouter(db, false) }
func newRouter(db *gorm.DB, secure bool) *gin.Engine {
	return configuredRouter(db, secure, challenge{})
}
func configuredRouter(db *gorm.DB, secure bool, v challenge) *gin.Engine {
	a := routes{db, gin.New()}
	a.e.SetTrustedProxies(nil)
	a.e.Use(requestLog, func(c *gin.Context) { c.Set("secureCookie", secure); c.Set("challenge", v) })
	a.e.NoRoute(func(c *gin.Context) { report(c, failure{404, "接口不存在"}) })
	for _, p := range []string{"", "/admin"} {
		a.route("GET", p+"/session", false, session)
		a.preparedRoute("POST", p+"/login", false, prepareLogin)
		a.post(p+"/logout", func(r *request) any {
			r.exec("DELETE FROM web_session WHERE token=?", r.token)
			r.setCookie("", -1)
			return nil
		})
	}
	a.preparedRoute("POST", "/register", false, prepareRegistration)
	a.catalog()
	a.cart()
	a.orders()
	a.account()
	a.admin()
	spec := document(a.e.Routes())
	a.e.GET("/api/openapi.json", func(c *gin.Context) { c.JSON(200, spec) })
	return a.e
}
func connectDB(dsn string) (*gorm.DB, error) {
	return gorm.Open(postgres.Open(dsn), &gorm.Config{Logger: logger.Default.LogMode(logger.Silent)})
}
func main() {
	slog.SetDefault(slog.New(slog.NewJSONHandler(os.Stderr, nil)))
	gin.SetMode(gin.ReleaseMode)
	cfg, err := loadConfig()
	if err == nil {
		err = serve(cfg)
	}
	if err != nil {
		slog.Error("startup", "error", err.Error())
		os.Exit(1)
	}
}
