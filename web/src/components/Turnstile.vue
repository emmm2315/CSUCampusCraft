<script lang="ts">
// Shared across login, registration and admin login in this tab. Removing a
// timed-out script does not necessarily cancel its underlying browser request.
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
let downloadFailed = false;
</script>

<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref } from "vue";
const props = defineProps<{ site: string; action: string }>();
const token = defineModel<string>({ required: true });
const slot = ref<HTMLElement>();
const failed = ref(false);
let id: string | undefined;
let timeout: number | undefined;
let listeners: AbortController | undefined;
function stopWaiting() {
  clearTimeout(timeout);
  listeners?.abort();
}
function scriptFailed() {
  stopWaiting();
  downloadFailed = true;
  script?.remove();
  fail();
}
function clear() {
  token.value = "";
}
function fail() {
  clear();
  failed.value = true;
}
function render() {
  stopWaiting();
  if (!slot.value || id !== undefined) return;
  if (!window.turnstile) return scriptFailed();
  downloadFailed = false;
  try {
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
      "expired-callback": fail,
      "timeout-callback": fail,
    });
  } catch {
    fail();
  }
}
function reset() {
  clear();
  failed.value = false;
  if (id === undefined || !window.turnstile) {
    id = undefined;
    load(true);
    return;
  }
  try {
    window.turnstile.reset(id);
  } catch {
    fail();
  }
}
let script: HTMLScriptElement | undefined;
function load(retry = false) {
  if (window.turnstile) {
    render();
    return;
  }
  const pending = document.querySelector<HTMLScriptElement>("#cf-turnstile");
  if (!pending && downloadFailed && !retry) return fail();
  script = pending || document.createElement("script");
  listeners = new AbortController();
  const options = { once: true, signal: listeners.signal };
  script.addEventListener("load", render, options);
  script.addEventListener("error", scriptFailed, options);
  // Login and registration can share one pending download. Its deadline belongs
  // to the script, so navigating between forms cannot extend the wait.
  const now = performance.now();
  script.dataset.deadline ??= String(now + 12000);
  timeout = window.setTimeout(
    scriptFailed,
    Math.max(0, Number(script.dataset.deadline) - now),
  );
  if (!script.isConnected) {
    script.id = "cf-turnstile";
    script.src =
      "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
    // Chromium can coalesce a second request with a stalled first download.
    // Use Turnstile's onload callback on retries for a distinct script URL.
    if (retry) {
      const callback = "craftReady" + Date.now();
      const callbacks = window as unknown as Record<string, () => void>;
      callbacks[callback] = render;
      listeners.signal.addEventListener("abort", () => {
        delete callbacks[callback];
      });
      script.src += "&onload=" + callback;
    }
    script.async = true;
    document.head.appendChild(script);
  }
}
onMounted(() => load());
onBeforeUnmount(() => {
  stopWaiting();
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
