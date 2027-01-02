import { createPinia } from "pinia";
import { createApp } from "vue";
import { createRouter, createWebHistory } from "vue-router";
import App from "./App.vue";
import { useSessionStore } from "./store";
import "./style.css";
const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    ...["/", "/topics", "/products", "/products/:id(\\d+)", "/favorites"].map(
      (path) => ({
        path,
        component: () => import("./Catalog.vue"),
        meta: { private: path === "/favorites" },
      }),
    ),
    ...["/cart", "/checkout"].map((path) => ({
      path,
      component: () => import("./Cart.vue"),
      meta: { private: true },
    })),
    ...[
      "/orders",
      "/orders/:id(\\d+)",
      "/admin/orders",
      "/admin/orders/:id(\\d+)",
    ].map((path) => ({
      path,
      component: () => import("./Orders.vue"),
      meta: { private: true },
    })),
    ...[
      "/admin",
      "/admin/categories",
      "/admin/customers",
      "/admin/reviews",
    ].map((path) => ({
      path,
      component: () => import("./Admin.vue"),
      meta: { private: true },
    })),
    {
      path: "/account",
      component: () => import("./Account.vue"),
      meta: { private: true },
    },
    {
      path: "/admin/products",
      component: () => import("./Inventory.vue"),
      meta: { private: true },
    },
    // Distinct route records let visitors switch forms without a page reload.
    ...["/login", "/admin/login", "/register"].map((path) => ({
      path,
      component: () => import("./Access.vue"),
    })),
    { path: "/:pathMatch(.*)*", component: { render: () => "未找到页面" } },
  ],
  scrollBehavior: (_to, _from, pos) => pos || { top: 0 },
});
// Keep form data intact until the visitor chooses to reload a missing chunk.
const pinia = createPinia();
router.onError((error, to) => {
  if (
    !/dynamically imported module|module script|preload CSS|loading chunk/i.test(
      error.message,
    )
  )
    return;
  const session = useSessionStore(pinia);
  session.retryPath = router.resolve(to.fullPath).href;
  session.notice = "页面资源加载失败，可能已发布新版本。请重新加载目标页面。";
});
createApp(App).use(pinia).use(router).mount("#app");
