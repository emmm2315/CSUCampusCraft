import { createPinia } from "pinia";
import { createApp } from "vue";
import { createRouter, createWebHistory } from "vue-router";
import App from "./App.vue";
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
    {
      path: "/login",
      alias: ["/admin/login", "/register"],
      component: () => import("./Access.vue"),
    },
    { path: "/:pathMatch(.*)*", component: { render: () => "未找到页面" } },
  ],
  scrollBehavior: (_to, _from, pos) => pos || { top: 0 },
});
createApp(App).use(createPinia()).use(router).mount("#app");
