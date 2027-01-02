import { chromium } from "playwright";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
if (process.env.CRAFT_DISPOSABLE !== "yes")
  throw Error(
    "Use a disposable demo database. This test changes the alice cart and creates an order.",
  );
const base = process.env.WEB_URL || "http://127.0.0.1:4189";
const password =
  process.env.DEMO_PASSWORD ||
  readFileSync("../README.md", "utf8").match(
    /教学密码为\s*\x60([^\x60]+)\x60/,
  )[1];
const browser = await chromium.launch({
  channel: process.env.BROWSER_CHANNEL || "msedge",
  headless: true,
});
try {
  const page = await browser.newPage({
    viewport: { width: 1366, height: 850 },
  });
  page.setDefaultTimeout(6000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("response", (r) => {
    if (r.status() >= 400 && r.url().includes("/api/"))
      errors.push(r.status() + " " + r.url());
  });
  async function visit(path, selector) {
    await page.goto(base + path, { waitUntil: "networkidle" });
    await page.locator(selector).first().waitFor();
    assert.ok(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
    console.log("PASS", path);
  }
  async function login(name, prefix = "") {
    await visit(prefix + "/login", "input[type=password]");
    await page.getByLabel("用户名").fill(name);
    await page.getByLabel("密码").fill(password);
    await page.locator("form button[type=submit]").click();
    await page.waitForURL(base + (prefix || "/"));
  }
  // Simulate a tab running an earlier build whose login chunk was retired.
  const prior = await browser.newPage();
  prior.setDefaultTimeout(8000);
  await prior.goto(base + "/");
  await prior.locator(".hero").waitFor();
  await prior.route("**/assets/Access-*.js", (route) =>
    route.fulfill({ status: 404, body: "" }),
  );
  await prior.getByRole("link", { name: "登录", exact: true }).click();
  const reload = prior.getByRole("link", { name: "重新加载", exact: true });
  await reload.waitFor();
  assert.equal(await reload.getAttribute("href"), "/login");
  await prior.unroute("**/assets/Access-*.js");
  await reload.click();
  await prior.locator("input[autocomplete=username]").waitFor();
  await prior.close();
  console.log("PASS retired login chunk recovery");

  // Simulate both blocked scripts and hanging downloads without a real provider.
  for (const failure of ["blocked", "stalled"]) {
    const stalled = await browser.newPage();
    stalled.setDefaultTimeout(8000);
    await stalled.route("**/api/v1/session", (route) =>
      route.fulfill({
        json: { user: null, quantity: 0, siteKey: "test-only" },
      }),
    );
    let loads = 0;
    await stalled.route(
      "https://challenges.cloudflare.com/**",
      async (route) => {
        if (++loads === 1) {
          if (failure === "blocked") await route.abort();
          return;
        }
        await route.fulfill({
          contentType: "application/javascript",
          body: "window.turnstile={render(el){el.textContent='Verification loaded';return 'test'},remove(){}}",
        });
      },
    );
    await stalled.goto(base + "/login", { waitUntil: "domcontentloaded" });
    if (failure === "stalled") {
      await stalled.locator("#cf-turnstile").waitFor({ state: "attached" });
      // Keep the request pending across a form switch. A fresh 12s timer
      // after navigation would miss the remaining 7s window.
      await stalled.waitForTimeout(5000);
      await stalled.getByRole("link", { name: /免费注册/ }).click();
      await stalled.getByRole("heading", { name: "创建账号" }).waitFor();
      await stalled
        .getByRole("button", { name: "重新验证" })
        .waitFor({ timeout: 10000 });
      assert.equal(loads, 1);
      // After the timeout the next form must offer retry immediately.
      await stalled.getByRole("link", { name: /立即登录/ }).click();
      await stalled.getByRole("heading", { name: "欢迎回来" }).waitFor();
      await stalled
        .getByRole("button", { name: "重新验证" })
        .waitFor({ timeout: 2500 });
      assert.equal(loads, 1);
    }
    await stalled.getByLabel("用户名").fill("kept_input");
    await stalled
      .getByRole("button", { name: "重新验证" })
      .click({ timeout: 20000 });
    await stalled.getByText("Verification loaded").waitFor();
    assert.equal(await stalled.getByLabel("用户名").inputValue(), "kept_input");
    assert.equal(
      await stalled.locator("form button[type=submit]").isDisabled(),
      true,
    );
    await stalled.close();
    console.log("PASS verification retry after " + failure + " script");
  }
  await visit("/", ".hero");
  if (process.env.SHOTS)
    await page.screenshot({ path: process.env.SHOTS + "/home.png" });
  await visit("/products", ".card");
  assert.equal(await page.locator("article.card").count(), 12);
  await page.getByRole("link", { name: "2", exact: true }).click();
  await page.waitForURL(/page=2/);
  await page.locator(".card").first().waitFor();
  await visit("/?motion=calm", ".hero");
  await page.evaluate(() => window.scrollTo(0, 320));
  await page.waitForFunction(() =>
    document.documentElement.classList.contains("calm"),
  );
  assert.equal(
    await page.evaluate(() =>
      document.documentElement.style.getPropertyValue("--shift"),
    ),
    "0px",
  );
  await visit("/login", "input[autocomplete=username]");
  for (const [label, path, title] of [
    ["管理端登录", "/admin/login", "管理端登录"],
    ["用户登录", "/login", "欢迎回来"],
    ["免费注册", "/register", "创建账号"],
    ["立即登录", "/login", "欢迎回来"],
    ["免费注册", "/register", "创建账号"],
  ]) {
    await page.getByRole("link", { name: new RegExp(label) }).click();
    await page.waitForURL(base + path);
    await page.getByRole("heading", { name: title, exact: true }).waitFor();
  }
  const registered = "craft_" + Date.now();
  await page.getByLabel("用户名", { exact: true }).fill(registered);
  await page.getByLabel("密码", { exact: true }).fill(password);
  await page.getByLabel("确认密码", { exact: true }).fill(password);
  await page.getByRole("button", { name: /注册并登录/ }).click();
  await page.waitForURL(base + "/");
  await page.getByRole("button", { name: /退出/ }).click();
  await page.getByRole("link", { name: "登录", exact: true }).first().waitFor();
  await login("alice");
  await visit("/products/1", "img.cover");
  await page.getByRole("button", { name: "加入购物车" }).click();
  await page.waitForURL(base + "/cart");
  await page.locator("article").first().waitFor();
  if (process.env.SHOTS)
    await page.screenshot({ path: process.env.SHOTS + "/cart.png" });
  await page.setViewportSize({ width: 390, height: 844 });
  await visit("/cart", "article");
  if (process.env.SHOTS)
    await page.screenshot({ path: process.env.SHOTS + "/mobile.png" });
  await page.setViewportSize({ width: 1366, height: 850 });
  while (await page.locator("article").count()) {
    const count = await page.locator("article").count();
    await page.getByRole("button", { name: "移除" }).first().click();
    await page.waitForFunction(
      (n) => document.querySelectorAll("article").length < n,
      count,
    );
  }
  await visit("/products/1", "img.cover");
  await page.getByRole("button", { name: "加入购物车" }).click();
  await page.getByText("整车结算").click();
  await page.getByText("提交订单").click();
  await page.waitForURL(/orders\/\d+$/);
  await page
    .getByRole("button", { name: "取消订单并返库", exact: true })
    .click();
  await page.getByRole("dialog").getByRole("button", { name: "返回" }).click();
  await page
    .getByRole("button", { name: "取消订单并返库", exact: true })
    .click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "确认取消订单并返库" })
    .click();
  await page.locator("h1").filter({ hasText: "已取消" }).waitFor();
  await visit("/account", "input[type=email]");
  await visit("/favorites", "article");
  await visit("/topics", "article");
  await visit("/admin/login", "input[type=password]");
  await page.getByLabel("用户名").fill("admin");
  await page.getByLabel("密码").fill(password);
  await page.locator("form button[type=submit]").click();
  await page.waitForURL(base + "/admin");
  await page.locator(".card").first().waitFor();
  await visit("/admin/products", ".thumb");
  await page.getByText("编辑与相册").first().click();
  await page.getByText("保存商品").waitFor();
  await visit("/admin/categories", ".line");
  await visit("/admin/customers", "article");
  await visit("/admin/reviews", "article");
  await visit("/admin/orders", "article");
  await page.setViewportSize({ width: 390, height: 844 });
  await visit("/products", ".card");
  await visit("/cart", "h1");
  assert.deepEqual(errors, []);
  console.log("PASS checkout, cancel, dual sessions and mobile");
} catch (error) {
  if (process.env.SHOTS) {
    for (const context of browser.contexts()) {
      for (const tab of context.pages()) {
        await tab
          .screenshot({
            path: process.env.SHOTS + "/failure.png",
            mask: [tab.locator("input,textarea")],
          })
          .catch(() => {});
      }
    }
  }
  throw error;
} finally {
  await browser.close();
}
