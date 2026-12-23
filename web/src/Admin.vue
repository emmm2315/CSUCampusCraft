<script setup lang="ts">
import Pager from "./components/Pager.vue";
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import {
  api,
  labels,
  type Page,
  type User,
  type Review,
  type Category,
} from "./api";
import { useSession } from "./store";
const { notice, run } = useSession();
const route = useRoute(),
  path = route.path;
const dashboard = ref<Record<string, number>>({}),
  users = ref<User[]>([]),
  reviews = ref<Review[]>([]),
  categories = ref<Category[]>([]);
const tiles: Record<string, [string, string]> = {
  live: ["在售商品", "products?status=ON_SALE"],
  drafts: ["草稿", "products?status=DRAFT"],
  paid: ["待发货", "orders?status=PAID"],
  enabled: ["启用顾客", "customers?status=ENABLED"],
  disabled: ["禁用顾客", "customers?status=DISABLED"],
  low: ["低库存", "products?status=ON_SALE&stock=LOW"],
  sold: ["已售罄", "products?status=ON_SALE&stock=SOLD_OUT"],
  shipped: ["已发货", "orders?status=SHIPPED"],
  completed: ["已完成", "orders?status=COMPLETED"],
  visible: ["公开评价", "reviews?status=VISIBLE"],
  unanswered: ["公开待回复", "reviews?status=VISIBLE&pending=1"],
};
const status = ref(String(route.query.status || "")),
  q = ref(""),
  pending = ref(!!route.query.pending);
const page = ref(1),
  total = ref(0);
function query() {
  return (
    path +
    "?" +
    new URLSearchParams({
      status: status.value,
      q: q.value,
      pending: pending.value ? "1" : "0",
      page: String(page.value),
      size: "10",
    })
  );
}
const empty = {
  id: 0,
  name: "",
  code: "",
  sort: 0,
  type: "STATIONERY",
  parent: 0,
};
const form = ref({ ...empty });
async function load() {
  switch (path) {
    case "/admin":
      dashboard.value = await api(path + "/dashboard");
      break;
    case "/admin/categories":
      categories.value = await api(path);
      break;
    case "/admin/customers":
      const customers = await api<Page<User>>(query());
      users.value = customers.items;
      total.value = customers.total;
      break;
    case "/admin/reviews":
      const result = await api<Page<Review>>(query());
      reviews.value = result.items;
      total.value = result.total;
      break;
  }
}
onMounted(() => load().catch((e) => (notice.value = e.message)));
function save(payload: unknown, id?: number) {
  run(async () => {
    await api(path + (id ? "/" + id : ""), payload);
    form.value = { ...empty };
    await load();
    notice.value = "已保存";
  });
}
</script>
<template>
  <template v-if="path === '/admin'"
    ><small>OPERATIONS / CSU</small>
    <h1>运营概览</h1>
    <div class="grid">
      <RouterLink
        class="card"
        v-for="(n, k) in dashboard"
        :key="k"
        :to="'/admin/' + tiles[k]![1]"
        ><small>{{ tiles[k]![0] }} ↗</small>
        <h1>{{ n }}</h1></RouterLink
      >
    </div></template
  >
  <template v-else-if="path === '/admin/categories'"
    ><h1>分类管理</h1>
    <form class="panel row" @submit.prevent="save(form)">
      <template v-if="!form.id"
        ><label
          >所属主题<select v-model.number="form.parent">
            <option :value="0">新建一级主题</option>
            <option
              v-for="c in categories.filter((x) => !x.parent_id)"
              :value="c.id"
            >
              {{ c.name }}
            </option>
          </select></label
        >
        <label v-if="form.parent"
          >类型<select v-model="form.type">
            <option value="STATIONERY">文具</option>
            <option value="SOUVENIR">纪念周边</option>
          </select></label
        >
        <label v-else
          >编码<input v-model="form.code" maxlength="21" required /></label
      ></template>
      <label>名称<input v-model="form.name" required /></label
      ><label
        >排序<input
          v-model.number="form.sort"
          type="number"
          min="0"
          required /></label
      ><button class="primary">{{ form.id ? "更新" : "新增" }}</button
      ><button type="button" @click="form = { ...empty }">重置</button>
    </form>
    <div v-for="c in categories" class="line row">
      <b class="grow">{{ c.name }} · {{ c.code }}</b
      >{{ c.sort_order
      }}<button
        @click="form = { ...empty, id: c.id, name: c.name, sort: c.sort_order }"
      >
        编辑</button
      ><button @click="save({ id: c.id, remove: true })">删除</button>
    </div></template
  >
  <template v-else>
    <h1>{{ path === "/admin/customers" ? "顾客管理" : "评价管理" }}</h1>
    <form
      class="row"
      @submit.prevent="
        page = 1;
        run(load);
      "
    >
      <input v-model="q" placeholder="关键词" aria-label="筛选" /><select
        v-model="status"
        aria-label="状态"
      >
        <option value="">全部状态</option>
        <option
          v-for="s in path === '/admin/customers'
            ? ['ENABLED', 'DISABLED']
            : ['VISIBLE', 'HIDDEN']"
          :value="s"
        >
          {{ labels[s] }}
        </option>
      </select>
      <label v-if="path === '/admin/reviews'" class="row"
        ><input type="checkbox" v-model="pending" />仅未回复</label
      >
      <button class="primary">查询</button>
    </form>
    <article v-for="u in users" class="line row">
      <div class="grow">
        <b>{{ u.display_name }} / {{ u.username }}</b>
        <p>
          {{ u.email }}　{{ u.phone }}　{{
            new Date(u.created_at).toLocaleDateString()
          }}
        </p>
      </div>
      <RouterLink :to="'/admin/orders?user=' + u.id">查看订单</RouterLink
      ><button
        @click="
          save(
            { status: u.status === 'ENABLED' ? 'DISABLED' : 'ENABLED' },
            u.id,
          )
        "
      >
        {{ u.status === "ENABLED" ? "禁用" : "启用" }}
      </button>
    </article>
    <article v-for="v in reviews" class="line">
      <b>{{ v.name }} · {{ v.username }}　{{ "★".repeat(v.rating) }}</b>
      <p>{{ v.content }}</p>
      <form
        class="row"
        @submit.prevent="
          save({ status: v.status, reply: v.admin_reply || '' }, v.id)
        "
      >
        <select v-model="v.status" aria-label="展示状态">
          <option value="VISIBLE">公开</option>
          <option value="HIDDEN">隐藏</option></select
        ><input
          class="grow"
          v-model="v.admin_reply"
          maxlength="300"
          placeholder="官方回复，留空清除"
          aria-label="官方回复"
        /><button>保存</button>
      </form>
    </article>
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
    />
    <p v-if="!users.length && !reviews.length">暂无匹配记录</p></template
  >
</template>
