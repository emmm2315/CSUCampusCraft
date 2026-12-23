<script setup lang="ts">
import ConfirmAction from "./components/ConfirmAction.vue";
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import { api, type Address } from "./api";
import { useSession } from "./store";
const { auth, notice, refresh, run } = useSession();
const router = useRouter(),
  user = auth.value.user!;
const profile = ref({
  name: user.display_name,
  email: user.email || "",
  phone: user.phone || "",
});
const empty = { name: "", phone: "", label: "", address: "", default: false };
const form = ref({ ...empty }),
  password = ref({ old: "", new: "", repeat: "" });
const addresses = ref<Address[]>([]),
  orders = ref(0),
  favorites = ref(0);
async function load() {
  addresses.value = await api("/addresses");
}
onMounted(async () => {
  try {
    await load();
    orders.value = (await api<{ total: number }>("/orders?size=1")).total;
    favorites.value = (await api<unknown[]>("/favorites")).length;
  } catch (e) {
    notice.value = (e as Error).message;
  }
});
function save() {
  run(async () => {
    await api("/profile", profile.value);
    await refresh();
    notice.value = "资料已更新";
  });
}
function change() {
  run(async () => {
    try {
      await api("/password", password.value);
      await router.replace("/login");
    } finally {
      password.value = { old: "", new: "", repeat: "" };
    }
  });
}
function address(action = "") {
  run(async () => {
    await api("/addresses" + action, action ? {} : form.value);
    if (!action) form.value = { ...empty };
    await load();
  });
}
</script>
<template>
  <h1>个人中心 / {{ user.username }}</h1>
  <div class="row">
    <RouterLink to="/orders">订单 {{ orders }}</RouterLink
    ><RouterLink to="/cart">购物车 {{ auth.quantity }}</RouterLink
    ><RouterLink to="/favorites">收藏 {{ favorites }}</RouterLink
    >地址 {{ addresses.length }}
  </div>
  <section class="split">
    <div>
      <form class="panel" @submit.prevent="save">
        <h2>个人资料</h2>
        <label
          >显示名<input v-model="profile.name" required maxlength="50" /></label
        ><label>邮箱<input v-model="profile.email" type="email" /></label
        ><label>电话<input v-model="profile.phone" type="tel" /></label
        ><button class="primary">保存资料</button>
      </form>
      <form class="panel" @submit.prevent="change">
        <h2>修改密码</h2>
        <label
          >原密码<input
            type="password"
            autocomplete="current-password"
            v-model="password.old"
            required
        /></label>
        <label
          >新密码<input
            type="password"
            autocomplete="new-password"
            v-model="password.new"
            minlength="8"
            maxlength="32"
            required
        /></label>
        <small>8–32 位，字母、数字、符号至少两类，不能有空白。</small>
        <label
          >确认新密码<input
            type="password"
            autocomplete="new-password"
            v-model="password.repeat"
            required /></label
        ><button>修改并重新登录</button>
      </form>
    </div>
    <div>
      <h2>收货地址</h2>
      <article class="line" v-for="a in addresses">
        <b>{{ a.label }} {{ a.is_default ? "· 默认" : "" }}</b>
        <p>
          {{ a.receiver_name }}　{{ a.receiver_phone }}<br />{{
            a.receiver_address
          }}
        </p>
        <button v-if="!a.is_default" @click="address('/' + a.id + '/default')">
          设为默认
        </button>
        <ConfirmAction
          title="删除地址"
          :message="'确定删除「' + a.label + '」？已下单的收货信息会保留。'"
          @confirm="address('/' + a.id + '/remove')"
        />
      </article>
      <form class="panel" @submit.prevent="address()">
        <h3>新增地址</h3>
        <label>标签<input v-model="form.label" maxlength="20" /></label>
        <label
          >收货人<input v-model="form.name" required maxlength="50" /></label
        ><label
          >电话<input
            v-model="form.phone"
            required
            type="tel"
            minlength="5"
            maxlength="30"
        /></label>
        <label
          >详细地址<input v-model="form.address" maxlength="255" required
        /></label>
        <label class="row"
          ><input type="checkbox" v-model="form.default" />设为默认</label
        ><button class="primary">添加地址</button>
      </form>
    </div>
  </section>
</template>
