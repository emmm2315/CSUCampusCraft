import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
export default defineConfig({
  plugins: [vue()],
  base: process.env.CRAFT_BASE || "/",
  publicDir: "../assets",
  server: { proxy: { "/api": "http://127.0.0.1:8090" } },
  preview: { proxy: { "/api": "http://127.0.0.1:8090" } },
});
