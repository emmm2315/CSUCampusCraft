package main

import (
	"github.com/gin-gonic/gin"
	"net/http"
	"strings"
)

// The registered Gin paths determine the published operations. Fields with
// a leading * are required. All write routes share the same CSRF header.
var bodies = map[string]string{
	"/login":                      "*username *password turnstileToken",
	"/register":                   "*username *password *repeat displayName turnstileToken",
	"/favorites/:id":              "*save",
	"/cart":                       "*productId *quantity",
	"/cart/:id":                   "*quantity *version",
	"/cart/:id/remove":            "*version",
	"/orders":                     "*key *name *phone *address",
	"/profile":                    "*name email phone",
	"/password":                   "*old *new *repeat",
	"/addresses":                  "*name *phone *address label default",
	"/reviews/:id":                "*rating *content",
	"/admin/categories":           "id parent name code type sort remove",
	"/admin/products":             "id version *name *category *price sku summary description cover stock sort",
	"/admin/products/:id/:action": "version quantity status imageId path alt sort",
	"/admin/customers/:id":        "*status",
	"/admin/reviews/:id":          "*status reply",
}
var actions = map[string][]string{
	"/orders/:id/:action":         {"pay", "fail", "cancel", "complete", "repeat"},
	"/admin/orders/:id/:action":   {"ship"},
	"/addresses/:id/:action":      {"remove", "default"},
	"/admin/products/:id/:action": {"restock", "status", "image", "remove-image"},
}
var filters = map[string]string{
	"/products":        "q theme category type sort",
	"/admin/products":  "q theme category type sort status stock",
	"/orders":          "q status",
	"/admin/orders":    "q status user",
	"/admin/customers": "q status",
	"/admin/reviews":   "q status pending",
}

func field(name string) M {
	switch name {
	case "id", "theme", "parent", "productId", "imageId", "category", "user":
		return M{"type": "integer", "format": "int64", "minimum": 1}
	case "version", "stock", "sort":
		return M{"type": "integer", "minimum": 0}
	case "quantity":
		return M{"type": "integer", "minimum": 1}
	case "rating":
		return M{"type": "integer", "minimum": 1, "maximum": 5}
	case "save", "remove", "default":
		return M{"type": "boolean"}
	case "password", "old", "new", "repeat":
		return M{"type": "string", "format": "password", "writeOnly": true}
	case "page":
		return M{"type": "integer", "minimum": 1, "maximum": 2147483647}
	case "size":
		return M{"type": "integer", "minimum": 1, "maximum": 50}
	}
	return M{"type": "string"}
}
func bodyFields(path string) M {
	if path == "/admin/login" {
		path = "/login"
	}
	props := M{}
	var required []string
	for _, f := range strings.Fields(bodies[path]) {
		name := strings.TrimPrefix(f, "*")
		if name != f {
			required = append(required, name)
		}
		schema := field(name)
		if name == "quantity" && strings.HasPrefix(path, "/cart") {
			schema["maximum"] = 99
		}
		if name == "id" || name == "parent" {
			schema["minimum"] = 0
		}
		props[name] = schema
	}
	shape := M{"type": "object", "properties": props}
	if len(required) > 0 {
		shape["required"] = required
	}
	return M{"required": bodies[path] != "", "content": jsonType(shape)}
}
func jsonType(schema M) M { return M{"application/json": M{"schema": schema}} }
func responseShape(method, path string) M {
	obj := M{"type": "object"}
	array := M{"type": "array", "items": obj}
	if method == "GET" {
		if _, ok := filters[path]; ok {
			return M{"oneOf": []M{array, {"type": "object", "required": []string{"items", "total"}, "properties": M{"items": array, "total": M{"type": "integer"}}}}}
		}
		switch path {
		case "/categories", "/admin/categories", "/cart", "/addresses", "/favorites":
			return array
		}
	}
	return obj
}
func document(routes gin.RoutesInfo) M {
	paths := map[string]M{}
	for _, route := range routes {
		path := strings.TrimPrefix(route.Path, "/api/v1")
		name := strings.NewReplacer(":id", "{id}", ":action", "{action}").Replace(path)
		if paths[name] == nil {
			paths[name] = M{}
		}
		op := M{"summary": route.Method + " " + name,
			"responses": M{"200": M{"description": "成功", "content": jsonType(responseShape(route.Method, path))}, "default": M{"description": "参数、权限、资源、版本或服务错误", "content": jsonType(M{"type": "object", "required": []string{"error"}, "properties": M{"error": field("error"), "code": field("code"), "requestId": field("requestId")}})}}}
		var params []M
		if strings.Contains(path, ":id") {
			params = append(params, M{"in": "path", "name": "id", "required": true, "schema": field("id")})
		}
		if values := actions[path]; values != nil {
			params = append(params, M{"in": "path", "name": "action", "required": true, "schema": M{"type": "string", "enum": values}})
		}
		if route.Method == http.MethodPost {
			params = append(params, M{"in": "header", "name": "X-Campus-Request", "required": true, "schema": M{"type": "string", "enum": []string{"1"}}})
			op["requestBody"] = bodyFields(path)
		} else if f, ok := filters[path]; ok {
			for _, key := range strings.Fields(f + " page size") {
				schema := field(key)
				if key == "sort" || key == "stock" {
					schema = field("text")
				}
				params = append(params, M{"in": "query", "name": key, "schema": schema})
			}
		}
		if len(params) > 0 {
			op["parameters"] = params
		}
		public := path == "/register" || strings.HasSuffix(path, "/session") || strings.HasSuffix(path, "/login") || path == "/products" || path == "/products/:id" || path == "/categories"
		if !public {
			role := "CUSTOMER"
			if strings.HasPrefix(path, "/admin/") {
				role = "ADMIN"
			}
			op["security"] = []M{{role: []string{}}}
		}
		paths[name][strings.ToLower(route.Method)] = op
	}
	schemes := M{}
	for _, role := range []string{"CUSTOMER", "ADMIN"} {
		schemes[role] = M{"type": "apiKey", "in": "cookie", "name": "craft_" + role}
	}
	return M{"openapi": "3.0.3", "info": M{"title": "CSU Campus Craft", "version": "1.0.0", "description": "分页接口传 page 或 size 时返回 items 与 total，否则兼容数组。写请求需要同源请求头。"}, "servers": []M{{"url": "/api/v1"}}, "paths": paths, "components": M{"securitySchemes": schemes}}
}
