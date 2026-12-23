<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { useRouter, useRoute } from "vue-router";
import { api, money, fallback, type Line, type Address } from "./api";
import { useSession } from "./store";
const { refresh, run, notice, busy } = useSession();
const router = useRouter(),
  checkout = useRoute().path === "/checkout";
const items = ref<Line[]>([]),
  addresses = ref<Address[]>([]),
  counts = ref<Record<number, number>>({});
const shipping = ref({ name: "", phone: "", address: "" }),
  key = ref("");
const total = computed(
  () =>
    items.value.reduce(
      (s, l) => s + (l.reason ? 0 : Math.round(l.subtotal * 100)),
      0,
    ) / 100,
);
const invalid = computed(() => items.value.some((l) => l.reason));
function choose(a: Address) {
  shipping.value = {
    name: a.receiver_name,
    phone: a.receiver_phone,
    address: a.receiver_address,
  };
}
async function load() {
  if (checkout) {
    const res = await api<{ items: Line[]; key: string }>("/checkout", {});
    items.value = res.items;
    key.value = res.key;
    addresses.value = await api("/addresses");
    if (addresses.value[0]) choose(addresses.value[0]);
  } else items.value = await api("/cart");
  for (const l of items.value) counts.value[l.id] = l.quantity;
}
onMounted(() => load().catch((e) => (notice.value = e.message)));
function edit(l: Line, remove = false) {
  run(async () => {
    await api("/cart/" + l.id + (remove ? "/remove" : ""), {
      quantity: counts.value[l.id],
      version: l.version,
    });
    await Promise.all([load(), refresh()]);
  });
}
function submit() {
  run(async () => {
    const o = await api<{ id: number }>("/orders", {
      ...shipping.value,
      key: key.value,
    });
    await router.replace("/orders/" + o.id);
  });
}
</script>
<template>
  <small>SHOPPING / {{ checkout ? "02" : "01" }}</small>
  <h1>{{ checkout ? "确认订单" : "我的购物车" }}</h1>
  <RouterLink v-if="checkout" to="/cart">← 返回购物车</RouterLink>
  <p v-else-if="!items.length">
    购物车还是空的。<RouterLink to="/products">去选购 →</RouterLink>
  </p>
  <div class="basket-layout">
    <div>
      <article v-for="l in items" :key="l.id" class="line row">
        <img
          class="thumb"
          :src="'/' + l.cover_image"
          :alt="l.name"
          @error="fallback"
        />
        <div class="grow">
          <b>{{ l.name }}</b>
          <p>
            {{ money(l.price) }} × {{ l.quantity }}　<span class="danger">{{
              l.reason
            }}</span>
          </p>
        </div>
        <form class="row" v-if="!checkout" @submit.prevent="edit(l)">
          <label
            >数量<input
              type="number"
              v-model.number="counts[l.id]"
              min="1"
              max="99"
              required /></label
          ><button :disabled="busy">更新</button
          ><button type="button" :disabled="busy" @click="edit(l, true)">
            移除
          </button>
        </form>
        <strong>{{ l.reason ? "不计入" : money(l.subtotal) }}</strong>
      </article>
    </div>
    <section v-if="items.length" class="panel basket-summary">
      <h2>{{ invalid ? "有效条目小计" : "商品合计" }}　{{ money(total) }}</h2>
      <p v-if="invalid">请先处理失效商品后再结算。</p>
      <button
        v-if="!checkout"
        :disabled="invalid || busy"
        class="primary"
        @click="router.push('/checkout')"
      >
        整车结算 →
      </button>
      <form v-else @submit.prevent="submit">
        <div class="row">
          <button v-for="a in addresses" type="button" @click="choose(a)">
            {{ a.label }} · {{ a.receiver_name }}
          </button>
        </div>
        <div class="row">
          <label
            >收货人<input
              v-model="shipping.name"
              required
              maxlength="50" /></label
          ><label
            >电话<input
              v-model="shipping.phone"
              required
              maxlength="30" /></label
          ><label class="grow"
            >收货地址<input
              v-model="shipping.address"
              required
              maxlength="255" /></label
          ><button class="primary" :disabled="busy || !key">提交订单</button>
        </div>
      </form>
    </section>
  </div>
</template>
