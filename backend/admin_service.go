package main

import (
	"path"
	"regexp"
	"strings"
)

type categoryInput struct {
	ID, Parent       int64
	Name, Code, Type string
	Sort             int
	Remove           bool
}

func applyCategory(r *service, in categoryInput) any {
	if in.Remove {
		require(r.deleteCategory(in.ID) == 1, 404, "分类不存在")
		return nil
	}
	name := strings.TrimSpace(in.Name)
	require(valid(name, 50) && in.Sort >= 0, 400, "请检查分类名称和排序")
	if in.ID > 0 {
		require(r.renameCategory(name, in.Sort, in.ID) == 1, 404, "分类不存在")
		return nil
	}
	code := strings.ToUpper(strings.TrimSpace(in.Code))
	if in.Parent > 0 {
		require(in.Type == "STATIONERY" || in.Type == "SOUVENIR", 400, "无效类型")
		require(r.parentCode(&code, in.Parent), 404, "主题不存在")
		code += "_" + in.Type
	} else {
		require(valid(code, 21), 400, "主题编码限 21 个字符")
	}
	r.createCategory(name, code, in.Parent, in.Sort)
	return nil
}
func imagePath(s string) bool {
	return valid(s, 255) && strings.HasPrefix(s, "images/") && path.Clean(s) == s && !strings.ContainsAny(s, "\\:%?#\r\n\t") && !strings.Contains(s, "..")
}

var priceRE = regexp.MustCompile(`^[0-9]{1,10}(\.[0-9]{1,2})?$`)

type saveProductInput struct {
	ID, Category                                  int64
	Version                                       *int64
	Name, SKU, Summary, Description, Cover, Price string
	Stock, Sort                                   int
}

func applySaveProduct(r *service, in saveProductInput) any {
	if in.Cover == "" {
		in.Cover = "images/catalog-placeholder.svg"
	}
	require(valid(in.Name, 120) && imagePath(in.Cover) && priceRE.MatchString(in.Price) && in.Stock >= 0 && in.Sort >= 0, 400, "请检查商品信息、图片路径和价格")
	require(r.validCategory(in.Category) == 1, 400, "请选择二级分类")
	if in.ID == 0 {
		in.SKU = strings.TrimSpace(in.SKU)
		require(valid(in.SKU, 40), 400, "请填写商品编码")
		r.insertProduct(in.SKU, in.Category, in.Name, in.Summary, in.Description, in.Cover, in.Price, in.Stock, in.Sort)
	} else {
		lockVersion(r, in.ID, in.Version)
		r.updateProduct(in.Category, in.Name, in.Summary, in.Description, in.Cover, in.Price, in.Sort, in.ID)
	}
	return nil
}
func lockVersion(r *service, id int64, expected *int64) {
	var version int64
	require(r.productVersion(&version, id), 404, "商品不存在")
	require(expected != nil && version == *expected, 409, "商品已变化，请重新加载")
}

type maintainInput struct {
	Version           *int64
	Status, Path, Alt string
	ImageID           int64
	Quantity, Sort    int
}

func applyMaintain(r *service, in maintainInput, id int64, action string) any {
	if action == "restock" {
		require(in.Quantity > 0, 400, "补货量须为正整数")
		require(r.restock(in.Quantity, id) == 1, 404, "商品不存在")
		return nil
	}
	lockVersion(r, id, in.Version)
	if action == "status" {
		require(in.Status == "DRAFT" || in.Status == "ON_SALE", 400, "状态无效")
		r.changeProductStatus(in.Status, id)
		return nil
	}
	if in.ImageID != 0 {
		require(r.imageBelongs(in.ImageID, id) == 1, 404, "图片不存在")
	}
	switch action {
	case "remove-image":
		require(r.removeImage(id, in.ImageID) == 1, 404, "图片不存在")
	case "image":
		require(imagePath(in.Path) && in.Sort >= 0, 400, "请检查站内图片路径和排序")
		if in.ImageID == 0 {
			r.insertImage(id, in.Path, in.Alt, in.Sort)
		} else if r.editImage(in.Path, in.Alt, in.Sort, in.ImageID) == 0 {
			return nil
		}
	default:
		panic(failure{404, "未知操作"})
	}
	r.bumpProduct(id)
	return nil
}
