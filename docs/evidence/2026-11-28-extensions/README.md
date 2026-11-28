# D3 扩展业务验收 · 2026-11-28

TST-36 与 TST-41～49 均通过。修复版与结构空库补测共 425 项断言、220 次 HTTP 请求和 250 条 SQL 记录。其中六类并发场景由独立会话和线程发起。基线与工具失败单独保留。执行人记录为 Codex（本人授权的自动验收）。[结果汇总](result.json) · [用例与通过条件](../../测试与验收用例.md#d3-扩展业务实测记录)

## 受测版本、构建与夹具

代码基线为 `85522681fc11f708915e5fe624615b3a0c0a2ad4`。修复版构建时包含四个产品文件的工作区改动。文件原始字节 SHA-256、受测 JAR SHA-256、初始化脚本摘要、进程、端口和隔离实例 UUID 见[修复版环境](final/environment.json)。[受测产品差异](tested-changes.patch) · [Git 文件对象](tested-source.json)

JDK 21.0.12.1、Maven Wrapper 3.9.16、MySQL 8.4.9。用户端和管理端分别用根 Wrapper 执行 `.\mvnw.cmd -f <模块>/pom.xml clean verify`，均退出 0，分别用时 3.307 秒、3.167 秒。[用户端构建](build/build-user.log) · [管理端构建](build/build-admin.log)

基线使用两个私有实例。修复版在新的私有 MySQL 实例上为账户、订单与运营、专题收藏评价三套验收各准备一个独立 schema。每个 schema 从 02 导入十表种子数据，核对 42 项启用的 CHECK。补测专题零主题时另用私有实例从 01 导入十表空结构。数据对照使用独立 MySQL 连接读取行数、字段状态、时间或有序摘要。临时变更均限定在这些测试库。[基线环境](baseline/environment.json) · [后台基线环境](baseline_admin/environment.json) · [结构空库环境](empty/environment.json)

## 用例结果

| 用例 | 观察与证据 |
| --- | --- |
| TST-36 确认收货 | 本人 SHIPPED 成功转为 COMPLETED，重放保留首次时间。PAID、PENDING_PAYMENT、CANCELLED 均 409，越权 404。用户端与 A06/A07 状态一致，库存和成交明细保持原值。[断言](final/orders/checks.jsonl) · [SQL](final/orders/sql.jsonl) |
| TST-41 公开专题 | 游客核对 SQL 中的五大主题、精选顺序、49.00 元独立礼盒和三项拆解。五主题无在售商品时展示五处空态。另在零主题、零商品的结构空库实测 U10 返回 200，保留返回首页入口，页面无虚构主题或商品。[演示库断言](final/social/checks.jsonl) · [结构空库断言](empty/topics_empty/checks.jsonl) |
| TST-42 收藏 | 收藏、取消、跨会话持久化、勾连购物车、下架 404、100 条上限和 CSRF 通过。两会话切换同商品恢复原状态，两个商品争最后一位时一笔成功、一笔 409，最终 100 条。[HTTP](final/social/http.jsonl) · [并发](final/social/concurrency.jsonl) |
| TST-43 资料 | 更新仅影响当前用户。当前会话可用，另一个旧会话失效，Bob 的资料及历史订单快照无变化。非法字段 400，缺 CSRF 403。[断言](final/accounts/checks.jsonl) · [SQL](final/accounts/sql.jsonl) |
| TST-44 地址簿 | 接受 5 和 30 字符的合法电话。短值、超长、空白和非法字符 400 并定位电话字段。默认地址唯一，删除默认地址后递补。第 11 条 409。本人地址预填成功，他人地址设默认或删除 404，结算预览传入他人 ID 返回 200 且收货字段均为空。[HTTP](final/accounts/http.jsonl) · [SQL](final/accounts/sql.jsonl) |
| TST-45 改密 | 临时账号验证旧密码错误、确认不一致、复杂度、长度、字节数和 CSRF。合法请求 303，当前及旧会话之后都须重登。SQL 核对散列已变且 BCrypt cost 为 10，新凭据可登录，旧凭据失效。测试账号已删除。[断言](final/accounts/checks.jsonl) · [SQL](final/accounts/sql.jsonl) |
| TST-46 成交评价 | 评分和正文字段边界通过。非法参数 400，重复及订单状态不准许 409，越权 404，缺 CSRF 403。两会话争同一明细只新增一行，订单和明细摘要保持一致。[HTTP](final/social/http.jsonl) · [SQL](final/social/sql.jsonl) |
| TST-47 评价治理 | 访问控制、筛选、分页、未回复、非法状态和回复长度通过。隐藏、恢复、回复及清空只修改目标评价，前台可见性同步。重复清空返回 303，行值及时间保持不变。[断言](final/social/checks.jsonl) · [SQL](final/social/sql.jsonl) |
| TST-48 再来一单 | 核对可售合并、跳过 DRAFT 与售罄、20 SKU、99 件和库存三重边界。等待顾客行锁期间后台先完成下架或补货，释放后再购读到该结果。再购不扣库存，成交快照保持原值。[SQL](final/orders/sql.jsonl) · [并发](final/orders/concurrency.jsonl) |
| TST-49 运营 | 六张卡片与各自 SQL、链接列表总数均为 3/4/2/2/3/2。A04 核对在售 0/1/5/6 件、草稿 0/1 件、分页和非法或重复参数。[六项对照](final/orders/dashboard.jsonl) · [HTTP](final/orders/http.jsonl) |

并发使用 `threading.Barrier`、独立 HTTP 会话和额外的 MySQL 会话持锁，通过 `performance_schema.data_lock_waits` 核对等待。两个收货请求同时等待，均 303，只有一个回执提示首次完成。两次再购竞争分别覆盖后台下架先提交和补货先提交。三个收藏及评价并发场景各观测到两个等待中的数据库线程。[订单并发](final/orders/concurrency.jsonl) · [收藏与评价并发](final/social/concurrency.jsonl)

## 失败与修复后复测

| 基线 | 修复及复测 |
| --- | --- |
| TST-44 的 `receiverPhone=1` 返回 303 并插入一行。两次复现碰巧用了同一标签，第二个断言错误地期待累计只一条。基线 HTTP 和 SQL 同时记录了两次实际插入。[基线 HTTP](baseline/accounts_baseline/http.jsonl) · [基线 SQL](baseline/accounts_baseline/sql.jsonl) | 地址簿使用与个人资料相同的 5–30 字符电话规则，保持字段级提示。在新库同值重试返回 400，提示定位到收货电话，地址摘要一致。 |
| TST-46 的非法评分、未完成订单和重复评价均返回 303，业务拒绝只在跳转后提示。三者均未写评价。[基线 HTTP](baseline/social_baseline/http.jsonl) · [基线断言](baseline/social_baseline/checks.jsonl) | 评价控制器让既有异常处理返回 400 或 409。复测核对状态、错误代码和零写入，成功仍 303。 |
| TST-49 的控制台只展示四项。隐藏一条未回复评价后，待回复卡片显示 2，链接列表显示 3。[基线统计](baseline_admin/orders_baseline/dashboard.jsonl) | 模板补上已完成订单与公开评价，待回复入口带上 `status=VISIBLE`。复测六项统计与筛选列表均匹配。 |

工具记录。首次构建修复版时 Windows 仍锁住基线进程加载的 JAR，Maven clean 删除失败。停止基线进程后双端重跑成功。基线数据目录清理初次遇到 InnoDB 文件占用，核对独立实例标识后完成清理。[构建工具失败日志](build/tool-file-lock-user.log) · [基线账户与评价清理](baseline/cleanup.json) · [基线后台清理](baseline_admin/cleanup.json)

## 验收范围与归档

D4 保留完整 P0 回归，D5 保留浏览器视觉全量验收，D6 统一更新台账与 Word。此次并发的再来一单覆盖后台先提交，已有不合规地址数据的批量治理与改密之外的密码找回未实施。治理清空回复以实际受影响行和重复操作前后的值及时间为判据，本轮未复现异常。

各套件目录内提供原始 `http.jsonl`、`sql.jsonl` 和 `checks.jsonl`。私有实例已关闭，端口释放，隔离数据目录已删除。记录保留脱敏状态、路径和必要的字段摘要。[修复版清理](final/cleanup.json) · [结构空库清理](empty/cleanup.json) · [敏感扫描](privacy-check.json) · [文件校验](artifacts.sha256)
