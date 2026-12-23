<script setup lang="ts">
import { ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "./api";
import { useSession } from "./store";
import Turnstile from "./components/Turnstile.vue";
const route = useRoute(),
  router = useRouter();
const admin = route.path === "/admin/login",
  register = route.path === "/register";
const action = admin ? "admin_login" : register ? "register" : "login";
const { auth, busy, run } = useSession();
const username = ref(""),
  password = ref(""),
  repeat = ref(""),
  displayName = ref(""),
  token = ref(""),
  visible = ref(false);
const widget = ref<InstanceType<typeof Turnstile>>();
const base = import.meta.env.BASE_URL;
function submit() {
  run(async () => {
    if (register && password.value !== repeat.value)
      throw Error("两次密码输入不一致。");
    try {
      await api(route.path, {
        username: username.value,
        password: password.value,
        ...(register
          ? { repeat: repeat.value, displayName: displayName.value }
          : {}),
        turnstileToken: token.value,
      });
    } catch (error) {
      widget.value?.reset();
      password.value = "";
      repeat.value = "";
      throw error;
    }
    const next = String(route.query.next || "");
    const allowed =
      /^\/(?![\/\\])/.test(next) &&
      next.startsWith("/admin") === admin &&
      !["/login", "/register", "/admin/login"].includes(next.split("?")[0]);
    await router.replace(allowed ? next : admin ? "/admin" : "/");
  });
}
</script>
<template>
  <section class="access">
    <aside aria-hidden="true">
      <small>CSU　/　CAMPUS COLLECTION</small>
      <h2>CAMPUS<br />CRAFT<i>.</i></h2>
      <img :src="base + 'images/themes/landmark-stationery.svg'" alt="" />
      <div class="edition"><span>校园地标 · 文具系列</span><b>01 / 05</b></div>
    </aside>
    <div class="entry">
      <small>{{
        admin ? "STAFF ACCESS" : register ? "NEW MEMBER" : "MEMBER ACCESS"
      }}</small>
      <h1>{{ admin ? "管理端登录" : register ? "创建账号" : "欢迎回来" }}</h1>
      <p v-if="admin">使用管理员账号进入运营后台。</p>
      <p v-else>
        {{ register ? "已有账号？" : "还没有账号？" }}
        <RouterLink
          :to="{ path: register ? '/login' : '/register', query: route.query }"
          >{{ register ? "立即登录" : "免费注册" }} ↗</RouterLink
        >
      </p>
      <form @submit.prevent="submit">
        <label
          >用户名<input
            v-model.trim="username"
            required
            autocomplete="username"
            :maxlength="register ? 32 : 50"
            :pattern="register ? '[a-zA-Z0-9_]{3,32}' : undefined"
            :placeholder="
              register ? '3–32 位字母、数字或下划线' : '请输入用户名'
            "
        /></label>
        <label v-if="register"
          >昵称（选填）<input
            v-model.trim="displayName"
            maxlength="50"
            autocomplete="nickname"
            placeholder="默认使用用户名"
        /></label>
        <div class="pass">
          <label
            >密码<input
              v-model="password"
              :type="visible ? 'text' : 'password'"
              :autocomplete="register ? 'new-password' : 'current-password'"
              :minlength="register ? 8 : 1"
              :maxlength="register ? 32 : undefined"
              required
              placeholder="请输入密码"
          /></label>
          <button
            class="reveal"
            type="button"
            :aria-pressed="visible"
            @click="visible = !visible"
          >
            {{ visible ? "隐藏" : "显示" }}
          </button>
        </div>
        <template v-if="register"
          ><small
            >8–32 位，字母、数字、符号至少两类，不含空格。最多 72 字节。</small
          >
          <label
            >确认密码<input
              v-model="repeat"
              type="password"
              required
              autocomplete="new-password"
              placeholder="再次输入密码" /></label
        ></template>
        <Turnstile
          v-if="auth.siteKey"
          ref="widget"
          :site="auth.siteKey"
          :action="action"
          v-model="token"
        />
        <button
          class="primary"
          type="submit"
          :disabled="busy || (!!auth.siteKey && !token)"
        >
          {{ busy ? "处理中…" : register ? "注册并登录 →" : "登录 →" }}
        </button>
      </form>
      <div class="entry-foot">
        <RouterLink to="/">← 先逛逛</RouterLink
        ><RouterLink v-if="!register" :to="admin ? '/login' : '/admin/login'"
          >{{ admin ? "用户登录" : "管理端登录" }} ↗</RouterLink
        >
      </div>
    </div>
  </section>
</template>
<style scoped>
.access {
  display: grid;
  grid-template-columns: 1fr 1fr;
  max-width: 1000px;
  margin: 3vh auto;
  background: var(--panel);
  border: 1px solid var(--line);
}
aside {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  background: #1a1b1b;
  color: white;
  padding: 36px;
  overflow: hidden;
  position: relative;
  background-image: radial-gradient(#ffffff22 1px, transparent 1px);
  background-size: 16px 16px;
}
aside small,
aside i {
  color: var(--signal);
  font-style: normal;
}
aside h2 {
  font: 900 clamp(58px, 7vw, 96px) / 0.86 Saira;
  letter-spacing: -0.055em;
  padding: 0;
  border: 0;
  margin: 32px 0 8px;
}
aside img {
  transform: rotate(-7deg);
  width: 94%;
  margin: 24px auto 38px;
  max-height: 265px;
  object-fit: contain;
  filter: drop-shadow(0 16px 12px #0006);
}
.edition,
.entry-foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  border-top: 1px solid #8886;
  padding-top: 16px;
  font-size: 13px;
}
.entry {
  align-self: center;
  padding: clamp(24px, 5vw, 62px);
  min-width: 0;
}
.entry h1 {
  font-size: 34px;
  margin: 8px 0;
}
.entry p {
  color: var(--dim);
  margin: 0 0 24px;
}
.entry a {
  color: var(--ink);
  font-weight: 600;
}
.entry form {
  display: grid;
  gap: 16px;
}
.entry label {
  font-weight: 600;
}
.entry input {
  width: 100%;
  min-height: 48px;
  font-weight: 400;
}
.pass {
  position: relative;
}
.pass input {
  padding-right: 66px;
}
.reveal {
  position: absolute;
  bottom: 3px;
  right: 3px;
  border: 0;
  font-size: 13px;
}
.entry .primary {
  width: 100%;
  min-height: 50px;
  justify-content: space-between;
  padding-inline: 22px;
  font-size: 16px;
}
.entry-foot {
  margin-top: 26px;
}
@media (max-width: 760px) {
  .access {
    grid-template-columns: minmax(0, 1fr);
    max-width: 480px;
    margin: 0 auto;
  }
  aside {
    padding: 18px 24px;
  }
  aside h2 {
    font-size: 42px;
    margin: 12px 0 0;
  }
  aside img {
    position: absolute;
    width: 36%;
    right: 12px;
    bottom: 12px;
    margin: 0;
  }
  .edition {
    display: none;
  }
  .entry {
    padding: 24px max(10px, calc((100% - 340px) / 2));
  }
  .entry h1 {
    font-size: 28px;
  }
}
</style>
