<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "./api";
import { useSession } from "./store";
const { auth, refresh, notice, run, busy, reset } = useSession();
const route = useRoute(),
  router = useRouter();
const admin = computed(
  () => route.path === "/admin" || route.path.startsWith("/admin/"),
);
const prefix = computed(() => (admin.value ? "/admin" : ""));
const login = computed(() => route.path === prefix.value + "/login");
const dark = ref(localStorage.getItem("craft-theme") === "dark");
const credentials = ref({ username: "", password: "" }),
  ready = ref(false);
const links = computed<Record<string, string>>(() =>
  admin.value
    ? {
        控制台: "/admin",
        分类: "/admin/categories",
        商品: "/admin/products",
        订单: "/admin/orders",
        顾客: "/admin/customers",
        评价: "/admin/reviews",
        商城: "/",
      }
    : ({
        首页: "/",
        选购: "/products",
        专题企划: "/topics",
        心愿单: "/favorites",
        购物车: "/cart",
        我的订单: "/orders",
        个人中心: "/account",
        管理端: "/admin",
      } as Record<string, string>),
);
function enter() {
  if (!login.value)
    router.replace({
      path: prefix.value + "/login",
      query: { next: route.fullPath },
    });
}
window.addEventListener("expired", (e) => {
  if ((e as CustomEvent<boolean>).detail === admin.value) {
    reset(admin.value);
    enter();
  }
});
let seq = 0;
watch(
  () => route.fullPath,
  async () => {
    const current = ++seq;
    ready.value = false;
    notice.value = "";
    credentials.value.password = "";
    try {
      reset(admin.value);
      await refresh(admin.value);
      if (seq !== current) return;

      if (route.meta.private && !auth.value.user) return enter();
      ready.value = true;
    } catch (e) {
      notice.value = "连接失败，请检查 API 后重试";
    }
  },
  { immediate: true },
);
function signIn() {
  run(async () => {
    try {
      await api(prefix.value + "/login", credentials.value);
    } finally {
      credentials.value.password = "";
    }
    const next = String(route.query.next || "");
    await router.replace(
      /^\/(?![\/\\])/.test(next) && next.startsWith("/admin") === admin.value
        ? next
        : prefix.value || "/",
    );
  });
}
function signOut() {
  run(async () => {
    await api(prefix.value + "/logout", {});
    await refresh(admin.value);
    await router.push(admin.value ? "/admin/login" : "/");
  });
}
watch(
  dark,
  (v) => {
    document.documentElement.classList.toggle("dark", v);
    localStorage.setItem("craft-theme", v ? "dark" : "light");
  },
  { immediate: true },
);
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
let frame = 0;
function updateMotion() {
  const calm = reduced.matches || route.query.motion === "calm";
  const root = document.documentElement;
  root.classList.toggle("calm", calm);
  root.style.setProperty(
    "--shift",
    calm ? "0px" : Math.min(scrollY * 0.12, 42) + "px",
  );
  root.style.setProperty(
    "--drift",
    calm ? "0px" : -Math.min(scrollY * 0.06, 18) + "px",
  );
  frame = 0;
}
function schedule() {
  if (!frame) frame = requestAnimationFrame(updateMotion);
}
const observer = new ResizeObserver(([item]) => {
  if (item)
    document.documentElement.style.setProperty(
      "--bar-height",
      item.target.getBoundingClientRect().height + "px",
    );
});
watch(() => route.query.motion, schedule);
onMounted(() => {
  observer.observe(document.querySelector("header")!);
  updateMotion();
  window.addEventListener("scroll", schedule, { passive: true });
  reduced.addEventListener("change", schedule);
});
onUnmounted(() => {
  observer.disconnect();
  cancelAnimationFrame(frame);
  window.removeEventListener("scroll", schedule);
  reduced.removeEventListener("change", schedule);
});
</script>
<template>
  <a class="skip" href="#content">跳到主要内容</a>
  <header>
    <div class="wrap bar">
      <RouterLink class="brand" to="/"><b>CSU</b> CAMPUS CRAFT</RouterLink>
      <nav>
        <RouterLink v-for="(to, name) in links" :key="to" :to="to"
          >{{ name
          }}<em v-if="to === '/cart'">{{ auth.quantity }}</em></RouterLink
        >
      </nav>
      <button class="plain" @click="dark = !dark" aria-label="切换深浅主题">
        {{ dark ? "☀" : "◐" }}
      </button>
      <button v-if="auth.user" class="plain" @click="signOut">
        {{ auth.user.display_name }} · 退出</button
      ><RouterLink v-else :to="prefix + '/login'">登录</RouterLink>
    </div>
  </header>
  <main id="content" tabindex="-1" class="wrap">
    <div v-if="notice" class="notice" role="alert">
      {{ notice }} <button @click="$router.go(0)">重新加载</button>
    </div>
    <template v-if="ready">
      <form v-if="login" class="panel login" @submit.prevent="signIn">
        <small>CSU / ACCESS</small>
        <h1>{{ admin ? "管理端" : "用户端" }}登录</h1>
        <label
          >用户名<input
            v-model.trim="credentials.username"
            autocomplete="username"
            required
        /></label>
        <label
          >密码<input
            v-model="credentials.password"
            type="password"
            autocomplete="current-password"
            required
        /></label>
        <button class="primary" :disabled="busy">登录 →</button>
      </form>
      <RouterView v-else :key="route.fullPath" />
    </template>
  </main>
  <footer class="wrap">
    CSU CAMPUS CRAFT　 /　中南大学校园文创商城　·　教学模拟
  </footer>
</template>
