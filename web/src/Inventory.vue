<script setup lang="ts">
const assetBase = import.meta.env.BASE_URL;
import Pager from "./components/Pager.vue";
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import {
  api,
  money,
  fallback,
  labels,
  type Product,
  type Page,
  type Detail,
  type Category,
  type Gallery,
} from "./api";
import { useSession } from "./store";
const { run, notice } = useSession();
const route = useRoute(),
  items = ref<Product[]>([]),
  categories = ref<Category[]>([]),
  images = ref<Gallery[]>([]);
const filters = ref({
  q: "",
  category: "",
  stock: String(route.query.stock || ""),
  status: String(route.query.status || ""),
});
const empty = {
  id: 0,
  sku: "",
  name: "",
  category: 0,
  price: "",
  stock: 0,
  cover: "",
  summary: "",
  description: "",
  sort: 0,
  version: 0,
};
const form = ref({ ...empty }),
  editing = ref(false),
  page = ref(1),
  stock = ref<Record<number, number>>({});
const image = ref({ imageId: 0, path: "", alt: "", sort: 0 });
const total = ref(0);
async function load() {
  const data = await api<Page<Product>>(
    "/admin/products?" +
      new URLSearchParams({
        ...filters.value,
        page: String(page.value),
        size: "10",
      }),
  );
  total.value = data.total;
  items.value = data.items;
}
onMounted(async () => {
  try {
    categories.value = await api("/categories");
    await load();
  } catch (e) {
    notice.value = (e as Error).message;
  }
});
async function open(id = 0) {
  image.value = { imageId: 0, path: "", alt: "", sort: 0 };
  if (id) {
    const d = await api<Detail>("/admin/products/" + id),
      p = d.product;
    form.value = {
      id,
      version: p.version,
      name: p.name,
      sku: p.sku,
      price: String(p.price),
      stock: p.stock,
      category: p.category_id,
      cover: p.cover_image,
      summary: p.summary || "",
      description: p.description || "",
      sort: p.sort_order,
    };
    images.value = d.images;
  } else form.value = { ...empty };
  editing.value = true;
  window.scrollTo(0, 0);
}
function save() {
  run(async () => {
    await api("/admin/products", form.value);
    await load();
    editing.value = false;
    notice.value = "商品已保存";
  });
}
function action(id: number, verb: string, payload: unknown) {
  run(async () => {
    await api("/admin/products/" + id + "/" + verb, payload);
    await load();
    if (editing.value) await open(id);
    stock.value[id] = 1;
    notice.value = "已更新";
  });
}
function editImage(g: Gallery) {
  image.value = {
    imageId: g.id,
    path: g.image_path,
    alt: g.alt_text || "",
    sort: g.sort_order,
  };
}
</script>
<template>
  <h1>商品管理</h1>
  <template v-if="editing">
    <button @click="editing = false">← 返回列表</button>
    <form class="panel" @submit.prevent="save">
      <h2>{{ form.id ? "编辑商品" : "新建草稿" }}</h2>
      <div class="grid">
        <label
          >SKU<input
            v-model.trim="form.sku"
            :disabled="!!form.id"
            required /></label
        ><label>商品名<input v-model.trim="form.name" required /></label>
        <label
          >分类<select v-model.number="form.category" required>
            <option
              v-for="c in categories.filter((x) => x.parent_id)"
              :value="c.id"
            >
              {{ categories.find((t) => t.id === c.parent_id)?.name }} /
              {{ c.name }}
            </option>
          </select></label
        >
        <label
          >单价<input
            v-model.trim="form.price"
            inputmode="decimal"
            required /></label
        ><label
          >库存<input
            v-model.number="form.stock"
            type="number"
            min="0"
            :disabled="!!form.id"
            required /></label
        ><label
          >排序<input v-model.number="form.sort" type="number" min="0" required
        /></label>
      </div>
      <label
        >封面路径<input
          v-model.trim="form.cover"
          placeholder="images/catalog-placeholder.svg" /></label
      ><label>摘要<input v-model="form.summary" /></label
      ><label>说明<textarea v-model="form.description"></textarea></label
      ><button class="primary">保存商品</button>
    </form>
    <section v-if="form.id">
      <h2>商品相册</h2>
      <form
        class="row"
        @submit.prevent="
          action(form.id, 'image', { ...image, version: form.version })
        "
      >
        <label class="grow"
          >图片路径<input
            v-model="image.path"
            required
            placeholder="images/products/…" /></label
        ><label>替代文字<input v-model="image.alt" /></label
        ><label
          >排序<input
            v-model.number="image.sort"
            type="number"
            min="0"
            required /></label
        ><button class="primary">
          {{ image.imageId ? "保存修改" : "添加图片" }}
        </button>
      </form>
      <div v-for="g in images" class="line row">
        <img
          class="thumb"
          :src="assetBase + g.image_path"
          @error="fallback"
          :alt="g.alt_text"
        /><span class="grow">{{ g.sort_order }} · {{ g.image_path }}</span
        ><button @click="editImage(g)">编辑</button
        ><button
          @click="
            action(form.id, 'remove-image', {
              imageId: g.id,
              version: form.version,
            })
          "
        >
          移除
        </button>
      </div>
    </section>
  </template>
  <template v-else>
    <form
      class="row"
      @submit.prevent="
        page = 1;
        run(load);
      "
    >
      <input
        v-model="filters.q"
        placeholder="商品名称"
        aria-label="商品名"
      /><select v-model="filters.category" aria-label="分类">
        <option value="">全部分类</option>
        <option
          v-for="c in categories.filter((x) => x.parent_id)"
          :value="String(c.id)"
        >
          {{ c.code }}
        </option></select
      ><select v-model="filters.status" aria-label="状态">
        <option value="">全部状态</option>
        <option value="DRAFT">草稿</option>
        <option value="ON_SALE">上架</option>
      </select>
      <select v-model="filters.stock" aria-label="库存">
        <option value="">全部库存</option>
        <option value="LOW">低库存</option>
        <option value="SOLD_OUT">售罄</option></select
      ><button>查询</button
      ><button type="button" class="primary" @click="run(() => open())">
        新建商品
      </button>
    </form>
    <div class="line row" v-for="p in items" :key="p.id">
      <img
        class="thumb"
        :src="assetBase + p.cover_image"
        @error="fallback"
        :alt="p.name"
      />
      <div class="grow">
        <b>{{ p.name }}</b
        ><br /><small>{{ p.sku }} / {{ labels[p.status] }}</small>
      </div>
      {{ money(p.price) }}　库存 {{ p.stock }}
      <button @click="run(() => open(p.id))">编辑与相册</button
      ><button
        @click="
          action(p.id, 'status', {
            version: p.version,
            status: p.status === 'DRAFT' ? 'ON_SALE' : 'DRAFT',
          })
        "
      >
        {{ p.status === "DRAFT" ? "上架" : "下架" }}
      </button>
      <form
        class="row"
        @submit.prevent="action(p.id, 'restock', { quantity: stock[p.id] })"
      >
        <input
          type="number"
          aria-label="补货数量"
          placeholder="增量"
          min="1"
          required
          v-model.number="stock[p.id]"
        /><button>补货</button>
      </form>
    </div>
    <p v-if="!items.length">暂无商品</p>
    <Pager
      :page="page"
      :size="10"
      :total="total"
      @change="
        (n) => {
          page = n;
          run(load);
        }
      "
  /></template>
</template>
