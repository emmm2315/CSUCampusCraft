import { ref } from "vue";
import { defineStore, storeToRefs } from "pinia";
import { api, type User } from "./api";

export const useSessionStore = defineStore("session", () => {
  const auth = ref<{ user: User | null; quantity: number; siteKey?: string }>({
    user: null,
    quantity: 0,
  });
  const retryPath = ref("");
  const notice = ref(""),
    busy = ref(false);

  let generation = 0;
  let activeAdmin = false;
  function reset(admin: boolean) {
    generation++;
    activeAdmin = admin;
    auth.value = { user: null, quantity: 0 };
  }
  async function refresh(admin = false) {
    if (admin !== activeAdmin) return;
    const seq = ++generation;
    const state = await api<typeof auth.value>(
      (admin ? "/admin" : "") + "/session",
    );
    if (seq === generation) auth.value = state;
  }
  async function run(fn: () => Promise<void>) {
    if (busy.value) return;
    busy.value = true;
    retryPath.value = "";
    notice.value = "";
    try {
      await fn();
    } catch (e) {
      notice.value = (e as Error).message;
    } finally {
      busy.value = false;
    }
  }

  return { auth, notice, busy, refresh, run, reset, retryPath };
});
export function useSession() {
  const store = useSessionStore();
  return {
    ...storeToRefs(store),
    run: store.run,
    refresh: store.refresh,
    reset: store.reset,
  };
}
