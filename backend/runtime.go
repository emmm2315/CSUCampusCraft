package main

import (
	"fmt"
	"log/slog"
	"net/http"
	"os"
	"strconv"
	"time"

	"github.com/gin-gonic/gin"
)

type config struct {
	DSN, Address string
	Secure       bool
	PoolSize     int
}

func loadConfig() (config, error) {
	cfg := config{DSN: os.Getenv("DATABASE_URL"), Address: os.Getenv("LISTEN_ADDR"), PoolSize: 16}
	if cfg.DSN == "" {
		return cfg, fmt.Errorf("DATABASE_URL is required")
	}
	if cfg.Address == "" {
		cfg.Address = "127.0.0.1:8090"
	}
	if value := os.Getenv("DB_POOL_SIZE"); value != "" {
		n, err := strconv.Atoi(value)
		if err != nil || n < 1 || n > 100 {
			return cfg, fmt.Errorf("DB_POOL_SIZE must be 1..100")
		}
		cfg.PoolSize = n
	}
	switch os.Getenv("COOKIE_SECURE") {
	case "1":
		cfg.Secure = true
	case "", "0":
	default:
		return cfg, fmt.Errorf("COOKIE_SECURE must be 0 or 1")
	}
	return cfg, nil
}

func requestLog(c *gin.Context) {
	start := time.Now()
	id := random()[:24]
	c.Header("X-Request-ID", id)
	c.Next()
	slog.Info("http", "request_id", id, "method", c.Request.Method, "route", c.FullPath(), "status", c.Writer.Status(), "duration_ms", time.Since(start).Milliseconds())
}

func report(c *gin.Context, f failure) {
	code := map[int]string{400: "INVALID_INPUT", 401: "AUTH_REQUIRED", 403: "FORBIDDEN", 404: "NOT_FOUND", 409: "CONFLICT", 500: "INTERNAL_ERROR", 503: "CHALLENGE_UNAVAILABLE"}[f.status]
	c.JSON(f.status, M{"error": f.text, "code": code, "requestId": c.Writer.Header().Get("X-Request-ID")})
}

func serve(cfg config) error {
	db, err := connectDB(cfg.DSN)
	if err != nil {
		return fmt.Errorf("database connection failed")
	}
	pool, err := db.DB()
	if err != nil {
		return err
	}
	defer pool.Close()
	pool.SetMaxOpenConns(cfg.PoolSize)
	pool.SetMaxIdleConns(min(8, cfg.PoolSize))
	pool.SetConnMaxLifetime(30 * time.Minute)
	if err = migrate(db); err != nil {
		return err
	}
	if len(os.Args) > 1 && os.Args[1] == "migrate" {
		return nil
	}
	v, err := challengeConfig()
	if err != nil {
		return err
	}
	server := http.Server{Addr: cfg.Address, Handler: configuredRouter(db, cfg.Secure, v), ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 20 * time.Second, WriteTimeout: 30 * time.Second, IdleTimeout: 60 * time.Second}
	return server.ListenAndServe()
}
