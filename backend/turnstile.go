package main

import (
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"net/url"
	"os"
	"strings"
	"time"
)

type challenge struct {
	Site, Secret, Host string
	client             *http.Client
}

func challengeConfig() (challenge, error) {
	v := challenge{Site: os.Getenv("TURNSTILE_SITE_KEY"), Secret: os.Getenv("TURNSTILE_SECRET_KEY"), Host: os.Getenv("TURNSTILE_HOSTNAME"), client: &http.Client{Timeout: 8 * time.Second}}
	if v.Site == "" && v.Secret == "" && v.Host == "" && os.Getenv("COOKIE_SECURE") != "1" {
		return v, nil
	}
	if v.Site == "" || v.Secret == "" || v.Host == "" {
		return v, fmt.Errorf("Turnstile configuration incomplete")
	}
	return v, nil
}
func (v challenge) verify(ctx context.Context, token, action string) {
	if v.Secret == "" {
		return
	}
	require(token != "" && len(token) <= 2048, 403, "请完成人机验证")
	form := url.Values{"secret": {v.Secret}, "response": {token}}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, "https://challenges.cloudflare.com/turnstile/v0/siteverify", strings.NewReader(form.Encode()))
	check(err)
	req.Header.Set("Content-Type", "application/x-www-form-urlencoded")
	res, err := v.client.Do(req)
	require(err == nil, 503, "验证服务暂时不可用，请重试")
	defer res.Body.Close()
	var result struct {
		Success          bool
		Hostname, Action string
	}
	require(res.StatusCode == 200 && json.NewDecoder(res.Body).Decode(&result) == nil, 503, "验证服务暂时不可用，请重试")
	require(result.Success && result.Hostname == v.Host && result.Action == action, 403, "人机验证未通过或已过期，请重试")
}
