package main

import (
	"path"
	"regexp"
	"strings"
)

func category(r *request) any {
	var in struct {
		ID, Parent       int64
		Name, Code, Type string
		Sort             int
		Remove           bool
	}
	r.bind(&in)
	if in.Remove {
		require(r.exec("DELETE FROM category WHERE id=?", in.ID) == 1, 404, "分类不存在")
		return nil
	}
	name := strings.TrimSpace(in.Name)
	require(valid(name, 50) && in.Sort >= 0, 400, "请检查分类名称和排序")
	if in.ID > 0 {
		require(r.exec("UPDATE category SET name=?,sort_order=? WHERE id=?", name, in.Sort, in.ID) == 1, 404, "分类不存在")
		return nil
	}
	code := strings.ToUpper(strings.TrimSpace(in.Code))
	if in.Parent > 0 {
		require(in.Type == "STATIONERY" || in.Type == "SOUVENIR", 400, "无效类型")
		require(r.scan(&code, "SELECT code FROM category WHERE id=? AND parent_id IS NULL FOR UPDATE", in.Parent), 404, "主题不存在")
		code += "_" + in.Type
	} else {
		require(valid(code, 21), 400, "主题编码限 21 个字符")
	}
	r.exec("INSERT INTO category(name,code,parent_id,sort_order) VALUES(?,?,NULLIF(?::bigint,0),?)", name, code, in.Parent, in.Sort)
	return nil
}
func imagePath(s string) bool {
	return valid(s, 255) && strings.HasPrefix(s, "images/") && path.Clean(s) == s && !strings.ContainsAny(s, "\\:%?#\r\n\t") && !strings.Contains(s, "..")
}

var priceRE = regexp.MustCompile(`^[0-9]{1,10}(\.[0-9]{1,2})?$`)

func saveProduct(r *request) any {
	var in struct {
		ID, Category                                  int64
		Version                                       *int64
		Name, SKU, Summary, Description, Cover, Price string
		Stock, Sort                                   int
	}
	r.bind(&in)
	if in.Cover == "" {
		in.Cover = "images/catalog-placeholder.svg"
	}
	require(valid(in.Name, 120) && imagePath(in.Cover) && priceRE.MatchString(in.Price) && in.Stock >= 0 && in.Sort >= 0, 400, "请检查商品信息、图片路径和价格")
	require(r.count("SELECT count(*) FROM category WHERE id=? AND parent_id IS NOT NULL", in.Category) == 1, 400, "请选择二级分类")
	if in.ID == 0 {
		require(valid(in.SKU, 40), 400, "请填写商品编码")
		r.exec("INSERT INTO product(sku,category_id,name,summary,description,cover_image,price,stock,sort_order) VALUES(?,?,?,?,?,?,?,?,?)", strings.TrimSpace(in.SKU), in.Category, in.Name, in.Summary, in.Description, in.Cover, in.Price, in.Stock, in.Sort)
	} else {
		lockVersion(r, in.ID, in.Version)
		r.exec("UPDATE product SET category_id=?,name=?,summary=?,description=?,cover_image=?,price=?,sort_order=?,version=version+1 WHERE id=? AND (category_id,name,coalesce(summary,''),coalesce(description,''),cover_image,price,sort_order) IS DISTINCT FROM (?::bigint,?,?,?, ?,?::numeric,?::integer)", in.Category, in.Name, in.Summary, in.Description, in.Cover, in.Price, in.Sort, in.ID, in.Category, in.Name, in.Summary, in.Description, in.Cover, in.Price, in.Sort)
	}
	return nil
}
func lockVersion(r *request, id int64, expected *int64) {
	var version int64
	require(r.scan(&version, "SELECT version FROM product WHERE id=? FOR UPDATE", id), 404, "商品不存在")
	require(expected != nil && version == *expected, 409, "商品已变化，请重新加载")
}
func maintain(r *request) any {
	var in struct {
		Version           *int64
		Status, Path, Alt string
		ImageID           int64
		Quantity, Sort    int
	}
	r.bind(&in)
	id := r.id()
	if r.Param("action") == "restock" {
		require(in.Quantity > 0, 400, "补货量须为正整数")
		require(r.exec("UPDATE product SET stock=stock+?,version=version+1 WHERE id=?", in.Quantity, id) == 1, 404, "商品不存在")
		return nil
	}
	lockVersion(r, id, in.Version)
	if r.Param("action") == "status" {
		require(in.Status == "DRAFT" || in.Status == "ON_SALE", 400, "状态无效")
		r.exec("UPDATE product SET status=?,version=version+1 WHERE id=? AND status<>?", in.Status, id, in.Status)
		return nil
	}
	if in.ImageID != 0 {
		require(r.count("SELECT count(*) FROM product_image WHERE id=? AND product_id=?", in.ImageID, id) == 1, 404, "图片不存在")
	}
	switch r.Param("action") {
	case "remove-image":
		require(r.exec("DELETE FROM product_image WHERE product_id=? AND id=?", id, in.ImageID) == 1, 404, "图片不存在")
	case "image":
		require(imagePath(in.Path) && in.Sort >= 0, 400, "请检查站内图片路径和排序")
		if in.ImageID == 0 {
			r.exec("INSERT INTO product_image(product_id,image_path,alt_text,sort_order) VALUES(?,?,?,?)", id, in.Path, in.Alt, in.Sort)
		} else if r.exec("UPDATE product_image SET image_path=?,alt_text=?,sort_order=? WHERE id=? AND (image_path,coalesce(alt_text,''),sort_order) IS DISTINCT FROM (?,?,?::integer)", in.Path, in.Alt, in.Sort, in.ImageID, in.Path, in.Alt, in.Sort) == 0 {
			return nil
		}
	default:
		panic(failure{404, "未知操作"})
	}
	r.exec("UPDATE product SET version=version+1 WHERE id=?", id)
	return nil
}
func dashboard(r *request) any {
	return r.one(`SELECT
 (SELECT count(*) FROM product WHERE status='ON_SALE') live,
 (SELECT count(*) FROM product WHERE status='DRAFT') drafts,
 (SELECT count(*) FROM product WHERE status='ON_SALE' AND stock between 1 and 5) low,
 (SELECT count(*) FROM product WHERE status='ON_SALE' AND stock=0) sold,
 (SELECT count(*) FROM sales_order WHERE status='PAID') paid,
 (SELECT count(*) FROM sales_order WHERE status='SHIPPED') shipped,
 (SELECT count(*) FROM sales_order WHERE status='COMPLETED') completed,
 (SELECT count(*) FROM store_user WHERE role='CUSTOMER' AND status='ENABLED') enabled,
 (SELECT count(*) FROM store_user WHERE role='CUSTOMER' AND status='DISABLED') disabled,
 (SELECT count(*) FROM product_review WHERE status='VISIBLE') visible,
 (SELECT count(*) FROM product_review WHERE status='VISIBLE' AND admin_reply IS NULL) unanswered`)
}
func (a routes) admin() {
	a.get("/admin/dashboard", dashboard)
	a.post("/admin/categories", category)
	a.post("/admin/products", saveProduct)
	a.post("/admin/products/:id/:action", maintain)
	a.get("/admin/customers", func(r *request) any {
		return r.page("SELECT id,username,display_name,email,phone,status,created_at FROM store_user WHERE role='CUSTOMER' AND (?::text='' OR status=?) AND strpos(lower(concat_ws(' ',username,display_name,email,phone)),lower(?))>0 ORDER BY id", r.Query("status"), r.Query("status"), strings.TrimSpace(r.Query("q")))
	})
	a.post("/admin/customers/:id", func(r *request) any {
		var in struct{ Status string }
		r.bind(&in)
		require(in.Status == "ENABLED" || in.Status == "DISABLED", 400, "状态错误")
		var old string
		require(r.scan(&old, "SELECT status FROM store_user WHERE role='CUSTOMER' AND id=? FOR UPDATE", r.id()), 404, "顾客不存在")
		if old != in.Status {
			r.exec("UPDATE store_user SET status=? WHERE id=?", in.Status, r.id())
		}
		return nil
	})
	a.get("/admin/reviews", func(r *request) any {
		return r.page("SELECT v.*,u.username,p.name FROM product_review v JOIN store_user u ON u.id=v.user_id JOIN product p ON p.id=v.product_id WHERE (?::text='' OR v.status=?) AND (? OR v.admin_reply IS NULL) AND strpos(lower(concat_ws(' ',p.name,v.content,u.username)),lower(?))>0 ORDER BY v.id DESC", r.Query("status"), r.Query("status"), r.Query("pending") != "1", strings.TrimSpace(r.Query("q")))
	})
	a.post("/admin/reviews/:id", func(r *request) any {
		var in struct{ Status, Reply string }
		r.bind(&in)
		require(in.Status == "VISIBLE" || in.Status == "HIDDEN", 400, "状态错误")
		reply := strings.TrimSpace(in.Reply)
		require(r.exec("UPDATE product_review SET status=?,admin_reply=nullif(?,''),replied_at=CASE WHEN ?::text='' THEN null WHEN admin_reply=? THEN replied_at ELSE now() END WHERE id=?", in.Status, reply, reply, reply, r.id()) == 1, 404, "评价不存在")
		return nil
	})
}
