import { ref } from "vue";
export interface Product {
  id: number;
  sku: string;
  name: string;
  summary: string;
  description: string;
  price: number;
  stock: number;
  status: string;
  cover_image: string;
  category_id: number;
  theme_id: number;
  theme: string;
  category: string;
  sort_order: number;
  version: number;
}
export interface Category {
  id: number;
  name: string;
  code: string;
  parent_id: number | null;
  sort_order: number;
}
export interface Address {
  id: number;
  label: string;
  receiver_name: string;
  receiver_phone: string;
  receiver_address: string;
  is_default: number;
}
export interface Review {
  id: number;
  rating: number;
  display_name: string;
  content: string;
  admin_reply: string;
  status: string;
  username: string;
  name: string;
}
export interface Gallery {
  id: number;
  image_path: string;
  alt_text: string;
  sort_order: number;
}
export interface Detail {
  product: Product;
  reviews: Review[];
  images: Gallery[];
  favorite: boolean;
}
export interface User {
  id: number;
  username: string;
  display_name: string;
  phone: string;
  email: string;
  status: string;
  created_at: string;
}
export interface Line {
  id: number;
  product_id: number;
  quantity: number;
  name: string;
  cover_image: string;
  price: number;
  stock: number;
  subtotal: number;
  reason: string;
  version: number;
}
export interface Order extends Address {
  order_no: string;
  status: string;
  total_amount: number;
  created_at: string;
  username: string;
  payment_no: string;
}
export interface OrderItem {
  id: number;
  product_name_snapshot: string;
  quantity: number;
  line_amount: number;
  unit_price: number;
  cover_image_snapshot: string;
  content: string;
  admin_reply: string;
}
export const auth = ref<{ user: User | null; quantity: number }>({
  user: null,
  quantity: 0,
});
export const notice = ref(""),
  busy = ref(false);
export const money = (n: number) => "¥" + Number(n).toFixed(2);
export const labels: Record<string, string> = {
  DRAFT: "草稿",
  ON_SALE: "上架",
  ENABLED: "启用",
  DISABLED: "禁用",
  PENDING_PAYMENT: "待支付",
  PAID: "待发货",
  SHIPPED: "已发货",
  COMPLETED: "已完成",
  CANCELLED: "已取消",
  VISIBLE: "公开",
  HIDDEN: "隐藏",
};
export function fallback(e: Event) {
  const el = e.target as HTMLImageElement;
  if (!el.src.endsWith("/catalog-placeholder.svg"))
    el.src = "/images/catalog-placeholder.svg";
}
export async function api<T>(path: string, data?: unknown): Promise<T> {
  const resp = await fetch(
    "/api/v1" + path,
    data === undefined
      ? {}
      : {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-Campus-Request": "1",
          },
          body: JSON.stringify(data),
        },
  );
  const value = await resp.json();
  if (!resp.ok) {
    if (resp.status === 401 && !path.endsWith("/login"))
      window.dispatchEvent(new Event("expired"));
    throw Error(value.error || "操作未完成");
  }
  return value;
}
export async function refresh(admin = false) {
  auth.value = await api((admin ? "/admin" : "") + "/session");
}
export async function run(fn: () => Promise<void>) {
  if (busy.value) return;
  busy.value = true;
  notice.value = "";
  try {
    await fn();
  } catch (e) {
    notice.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
