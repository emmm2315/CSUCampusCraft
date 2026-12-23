<script setup lang="ts">
const assetBase = import.meta.env.BASE_URL;
import ConfirmAction from "./components/ConfirmAction.vue";
import Pager from "./components/Pager.vue";
import { onMounted, ref } from "vue";
import { useRouter, useRoute } from "vue-router";
import {
  api,
  money,
  labels,
  fallback,
  type Order,
  type Page,
  type OrderItem,
} from "./api";
import { useSession } from "./store";
const { notice, run, busy } = useSession();
const route = useRoute(),
  router = useRouter(),
  admin = route.path.startsWith("/admin");
const base = admin ? "/admin/orders" : "/orders",
  single = route.path !== base;
const list = ref<Order[]>([]),
  order = ref<Order>(),
  items = ref<OrderItem[]>([]);
const q = ref(String(route.query.q || "")),
  status = ref(String(route.query.status || "")),
  page = ref(1),
  total = ref(0);
const forms = ref<Record<number, { rating: number; content: string }>>({});
async function load() {
  if (single) {
    const res = await api<{ order: Order; items: OrderItem[] }>(route.path);
    order.value = res.order;
    items.value = res.items;
    for (const i of res.items) forms.value[i.id] = { rating: 5, content: "" };
  } else {
    const data = await api<Page<Order>>(
      base +
        "?" +
        new URLSearchParams({
          q: q.value,
          page: String(page.value),
          size: "10",
          status: status.value,
          user: String(route.query.user || ""),
        }),
    );
    list.value = data.items;
    total.value = data.total;
  }
}
onMounted(() => load().catch((e) => (notice.value = e.message)));
function action(name: string) {
  run(async () => {
    const res = await api<{ added?: number; message?: string }>(
      route.path + "/" + name,
      {},
    );
    if (name === "repeat") {
      await router.push("/cart");
      notice.value =
        "本次加入 " + res.added + " 件，其余商品受库存或购物车上限限制。";
      return;
    }
    await load();
    notice.value = res.message || "订单状态已更新";
  });
}
function review(id: number) {
  run(async () => {
    await api("/reviews/" + id, forms.value[id]);
    await load();
  });
}
</script>
<template>
  <template v-if="!single">
    <h1>{{ admin ? "订单管理" : "我的订单" }}</h1>
    <form
      class="row"
      @submit.prevent="
        page = 1;
        run(load);
      "
    >
      <input
        v-model.trim="q"
        placeholder="完整订单号"
        aria-label="订单号"
      /><select v-model="status" aria-label="订单状态">
        <option value="">全部状态</option>
        <option
          v-for="s in [
            'PENDING_PAYMENT',
            'PAID',
            'SHIPPED',
            'COMPLETED',
            'CANCELLED',
          ]"
          :value="s"
        >
          {{ labels[s] }}
        </option></select
      ><button class="primary">查询</button>
    </form>
    <p v-if="!list.length">暂无符合条件的订单</p>
    <article v-for="o in list" class="line row">
      <div class="grow">
        <b>{{ o.order_no }}</b
        >　{{ admin ? o.username : "" }}<br /><small>{{
          new Date(o.created_at).toLocaleString("zh-CN")
        }}</small>
      </div>
      <b>{{ money(o.total_amount) }}</b
      >{{ labels[o.status]
      }}<RouterLink class="btn" :to="base + '/' + o.id">查看详情 →</RouterLink>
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
  </template>
  <section v-if="order">
    <RouterLink :to="base">← 订单列表</RouterLink>
    <h1>{{ labels[order.status] }}　{{ money(order.total_amount) }}</h1>
    <div class="panel">
      {{ order.order_no }}
      <p>
        {{ order.receiver_name }} · {{ order.receiver_phone }} ·
        {{ order.receiver_address }}
      </p>
      <small v-if="order.payment_no">模拟支付凭证 {{ order.payment_no }}</small>
    </div>
    <article class="line" v-for="i in items">
      <div class="row">
        <img
          class="thumb"
          :src="assetBase + i.cover_image_snapshot"
          @error="fallback"
          :alt="i.product_name_snapshot"
        /><b class="grow">{{ i.product_name_snapshot }}</b
        >{{ money(i.unit_price) }} × {{ i.quantity }}　{{
          money(i.line_amount)
        }}
      </div>
      <p v-if="i.content">{{ i.content }}　{{ i.admin_reply }}</p>
      <form
        v-else-if="!admin && order.status === 'COMPLETED'"
        class="row"
        @submit.prevent="review(i.id)"
      >
        <select aria-label="星级" v-model.number="forms[i.id].rating">
          <option v-for="n in 5" :value="n">{{ n }} 星</option></select
        ><input
          v-model="forms[i.id].content"
          required
          maxlength="500"
          aria-label="评价内容"
          placeholder="分享使用感受"
        /><button>发表评价</button>
      </form>
    </article>
    <div class="row" v-if="admin">
      <button
        v-if="order.status === 'PAID'"
        @click="action('ship')"
        class="primary"
      >
        模拟发货
      </button>
    </div>
    <div class="row" v-else>
      <template v-if="order.status === 'PENDING_PAYMENT'"
        ><button class="primary" :disabled="busy" @click="action('pay')">
          模拟支付成功</button
        ><button @click="action('fail')">模拟支付失败</button
        ><ConfirmAction
          title="取消订单并返库"
          :message="
            '订单 ' +
            order.order_no +
            ' 取消后将返还库存，商品不会自动放回购物车。'
          "
          @confirm="action('cancel')"
      /></template>
      <button
        v-if="order.status === 'SHIPPED'"
        class="primary"
        @click="action('complete')"
      >
        确认收货
      </button>
      <button :disabled="busy" @click="action('repeat')">再来一单</button>
    </div>
  </section>
</template>
