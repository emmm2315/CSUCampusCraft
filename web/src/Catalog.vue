<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import {
  api,
  money,
  fallback,
  type Product,
  type Page,
  type Category,
  type Detail,
} from "./api";
import { useSession } from "./store";
const { auth, refresh, run, notice, busy } = useSession();
const route = useRoute(),
  router = useRouter();
const home = route.path === "/",
  topics = route.path === "/topics",
  favorites = route.path === "/favorites";
const id = Number(route.path.split("/")[2]);
const categories = ref<Category[]>([]),
  items = ref<Product[]>([]),
  latest = ref<Product[]>([]),
  detail = ref<Detail>();
const graduation = computed(() =>
  categories.value.find((c) => c.code === "GRADUATION" && !c.parent_id),
);
const themes = computed(() => categories.value.filter((c) => !c.parent_id));
const filters = ref({
  theme: String(route.query.theme || ""),
  q: String(route.query.q || ""),
  sort: String(route.query.sort || ""),
  type: String(route.query.type || ""),
});
const total = ref(0);
const page = Math.max(1, Number(route.query.page) || 1);
const shown = computed(() =>
  favorites ? items.value.slice((page - 1) * 12, page * 12) : items.value,
);
const quantity = ref(1),
  slide = ref(0);
const gallery = computed(() =>
  detail.value?.images.length
    ? detail.value.images.map((i) => i.image_path)
    : [detail.value?.product.cover_image || "images/catalog-placeholder.svg"],
);
function step(n: number) {
  slide.value = (slide.value + n + gallery.value.length) % gallery.value.length;
}
function search() {
  router.push({ path: "/products", query: { ...filters.value } });
}
async function loadProducts() {
  if (favorites || topics) {
    const rows = await api<Product[]>(favorites ? "/favorites" : "/products");
    total.value = rows.length;
    return rows;
  }
  const query = new URLSearchParams({
    ...filters.value,
    page: String(home ? 1 : page),
    size: home ? "4" : "12",
  });
  const result = await api<Page<Product>>("/products?" + query);
  total.value = result.total;
  return result.items;
}
onMounted(async () => {
  try {
    if (id) {
      detail.value = await api("/products/" + id);
      return;
    }
    categories.value = await api("/categories");
    items.value = await loadProducts();
    if (home)
      latest.value = (
        await api<Page<Product>>("/products?sort=new&size=3")
      ).items;
  } catch (e) {
    notice.value = (e as Error).message;
  }
});
function add(productId: number, n = 1) {
  run(async () => {
    await api("/cart", { productId, quantity: n });
    await refresh();
    await router.push("/cart");
  });
}
function favorite(productId: number, save: boolean) {
  run(async () => {
    await api("/favorites/" + productId, { save });
    if (detail.value) detail.value.favorite = save;
    else items.value = await loadProducts();
  });
}
</script>
<template>
  <section v-if="detail" class="split">
    <div>
      <img
        class="cover"
        tabindex="0"
        @keydown.left="step(-1)"
        @keydown.right="step(1)"
        :src="'/' + gallery[slide]"
        @error="fallback"
        :alt="detail.product.name"
      />
      <div class="row">
        <button
          v-for="(img, i) in gallery"
          :key="i"
          :class="{ primary: i === slide }"
          @click="slide = i"
        >
          {{ i + 1 }}
        </button>
      </div>
    </div>
    <article class="panel">
      <RouterLink :to="'/products?theme=' + detail.product.theme_id"
        >{{ detail.product.theme }} / {{ detail.product.category }}</RouterLink
      >
      <h1>{{ detail.product.name }}</h1>
      <small>{{ detail.product.sku }}</small>
      <p>{{ detail.product.description }}</p>
      <h2>{{ money(detail.product.price) }}</h2>
      <p>
        {{
          detail.product.stock ? "现货 " + detail.product.stock + " 件" : "售罄"
        }}
      </p>
      <form class="row" v-if="auth.user" @submit.prevent="add(id, quantity)">
        <label
          >数量<input
            type="number"
            v-model.number="quantity"
            min="1"
            :max="Math.min(99, detail.product.stock)"
            required
        /></label>
        <button class="primary" :disabled="!detail.product.stock || busy">
          加入购物车</button
        ><button type="button" @click="favorite(id, !detail.favorite)">
          {{ detail.favorite ? "移出心愿单" : "收藏" }}
        </button>
      </form>
      <RouterLink
        v-else
        class="btn primary"
        :to="{ path: '/login', query: { next: route.fullPath } }"
        >登录后选购</RouterLink
      >
      <h3>商品评价 · {{ detail.reviews.length }}</h3>
      <div class="line" v-for="v in detail.reviews">
        <b>{{ v.display_name }}　{{ "★".repeat(v.rating) }}</b>
        <p>{{ v.content }}</p>
        <p v-if="v.admin_reply">官方回复 · {{ v.admin_reply }}</p>
      </div>
    </article>
  </section>
  <template v-else-if="!id">
    <section v-if="home" class="hero">
      <div>
        <small>中南大学校园文创　 /　 CAMPUS COLLECTION</small>
        <h1>CAMPUS<br />CRAFT<span>.</span></h1>
        <p>从潇湘校区的地标，到毕业季的纪念。</p>
        <RouterLink class="btn primary" to="/products">立即选购 ↗</RouterLink
        >　<RouterLink to="/topics">探索专题 →</RouterLink>
      </div>
      <RouterLink
        class="art"
        :to="graduation ? '/products?theme=' + graduation.id : '/products'"
        ><img src="/images/themes/graduation-box.svg" alt="毕业纪念礼盒"
      /></RouterLink>
    </section>
    <h1 v-else>
      {{ topics ? "校园文化专题" : favorites ? "心愿单" : "选购文创" }}
    </h1>
    <template v-if="topics"
      ><article class="panel" v-for="t in themes" :key="t.id">
        <h2>
          <RouterLink :to="'/products?theme=' + t.id"
            >{{ t.name }} ↗</RouterLink
          >
        </h2>
        <p v-if="t.code === 'GRADUATION'">
          毕业礼盒 · 方格本、纪念明信片与校园挂件，按整盒选购。
        </p>
        <div class="grid">
          <RouterLink
            class="card"
            v-for="p in items.filter((p) => p.theme_id === t.id).slice(0, 3)"
            :to="'/products/' + p.id"
            ><img
              :src="'/' + p.cover_image"
              @error="fallback"
              :alt="p.name"
            /><b>{{ p.name }}</b></RouterLink
          >
        </div>
      </article></template
    >
    <template v-else>
      <form
        class="row filters"
        :class="{ sticky: !home }"
        v-if="!favorites"
        @submit.prevent="search"
      >
        <input
          v-model="filters.q"
          maxlength="120"
          placeholder="搜索文创名称"
          aria-label="关键词"
        />
        <select v-model="filters.theme" aria-label="主题">
          <option value="">全部主题</option>
          <option v-for="t in themes" :value="String(t.id)">
            {{ t.name }}
          </option>
        </select>
        <select v-model="filters.type" aria-label="类型">
          <option value="">全部类型</option>
          <option>文具</option>
          <option>纪念周边</option>
        </select>
        <select v-model="filters.sort" aria-label="排序">
          <option value="">精选排序</option>
          <option value="new">新品优先</option>
          <option value="low">价格从低到高</option>
          <option value="high">价格从高到低</option></select
        ><button class="primary">查询</button>
      </form>
      <div v-if="home" class="row">
        <RouterLink
          class="btn"
          v-for="t in themes"
          :to="'/products?theme=' + t.id"
          >{{ t.name }} ↗</RouterLink
        >
      </div>
      <section
        v-for="group in home
          ? [
              { name: '精选推荐', list: shown },
              { name: '新品上架', list: latest },
            ]
          : [{ name: total + ' 件商品', list: shown }]"
        :key="group.name"
      >
        <h2>{{ group.name }}</h2>
        <div class="grid">
          <article class="card" v-for="p in group.list" :key="p.id">
            <RouterLink
              :to="p.status === 'ON_SALE' ? '/products/' + p.id : '/favorites'"
              ><img
                :src="'/' + p.cover_image"
                @error="fallback"
                :alt="p.name"
              /><small>{{ p.theme }} / {{ p.category }}</small>
              <h3>{{ p.name }}</h3>
              <b
                >{{ money(p.price) }}　{{
                  p.status !== "ON_SALE" ? "已下架" : p.stock ? "" : "售罄"
                }}</b
              ></RouterLink
            >
            <div class="row" v-if="favorites">
              <button @click="favorite(p.id, false)">移除</button
              ><button
                :disabled="!p.stock || p.status !== 'ON_SALE' || busy"
                @click="add(p.id)"
              >
                加购
              </button>
            </div>
          </article>
        </div>
        <p v-if="!group.list.length">
          暂无商品，<RouterLink to="/products">浏览全部 →</RouterLink>
        </p>
      </section>
      <div class="row" v-if="!home && total > 12">
        <RouterLink
          class="btn"
          v-for="n in Math.ceil(total / 12)"
          :class="{ primary: n === page }"
          :to="{ query: { ...route.query, page: n } }"
          >{{ n }}</RouterLink
        >
      </div>
    </template></template
  >
</template>
