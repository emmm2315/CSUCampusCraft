<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref } from "vue";
interface Turnstile {
  render(el: HTMLElement, options: Record<string, unknown>): string;
  remove(id: string): void;
  reset(id: string): void;
}
declare global {
  interface Window {
    turnstile?: Turnstile;
  }
}
const props = defineProps<{ site: string; action: string }>();
const token = defineModel<string>({ required: true });
const slot = ref<HTMLElement>();
const failed = ref(false);
let id: string | undefined;
function clear() {
  token.value = "";
}
function fail() {
  clear();
  failed.value = true;
}
function render() {
  if (!slot.value || !window.turnstile || id !== undefined) return;
  id = window.turnstile.render(slot.value, {
    sitekey: props.site,
    action: props.action,
    theme: document.documentElement.classList.contains("dark")
      ? "dark"
      : "light",
    size: "flexible",
    language: "zh-cn",
    callback: (v: string) => {
      failed.value = false;
      token.value = v;
    },
    "error-callback": fail,
    "expired-callback": clear,
    "timeout-callback": fail,
  });
}
function reset() {
  clear();
  failed.value = false;
  if (id !== undefined) window.turnstile?.reset(id);
  else load();
}
let script: HTMLScriptElement | undefined;
function load() {
  if (window.turnstile) {
    render();
    return;
  }
  script =
    document.querySelector<HTMLScriptElement>("#cf-turnstile") ||
    document.createElement("script");
  script.addEventListener("load", render, { once: true });
  script.addEventListener(
    "error",
    () => {
      script?.remove();
      fail();
    },
    { once: true },
  );
  if (!script.isConnected) {
    script.id = "cf-turnstile";
    script.src =
      "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
    script.async = true;
    document.head.appendChild(script);
  }
}
onMounted(load);
onBeforeUnmount(() => {
  script?.removeEventListener("load", render);
  if (id !== undefined) window.turnstile?.remove(id);
});
defineExpose({ reset });
</script>
<template>
  <div ref="slot" class="verification"></div>
  <p v-if="failed" role="alert">
    验证未完成。<button type="button" @click="reset">重新验证</button>
  </p>
</template>
