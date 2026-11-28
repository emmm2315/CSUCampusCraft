# D1 集成与冒烟 · 2026-11-28

本地分支 `feat/integration-final` 的双亲合并提交为 `853f663b728c6fb683ce6646e0b82c53a7e0cfc9`。本轮在 P1 和业务扩展基础上接入动效。最终冒烟使用该提交构建的两个 JAR，执行 50 个 HTTP 请求，86 项流程检查及 20 项真实浏览器检查均通过。完整验收安排在 D3/D4。[最终流程结果](attempt2/result.json) · [浏览器实测](attempt2/browser.json)

## 合并与构建

第一父提交为 P1 `3f17d311542e5704844c2e9e60dcd95a2d4c93ce`，第二父提交为动效 `47aa0a2020af4841b8485a0a4431390c646a1f9e`。两者共同基线为静态 UI `db87f1e`。执行过 `git fetch --all`，以 P1 为起点执行 `git merge --no-ff --no-commit origin/feat/ui-motion`，解决 8 处冲突后以指定信息提交。[逐项合并决定](conflict-decisions.md)

Windows 使用 JDK 21.0.12.1 和根 Wrapper Maven 3.9.16 构建。以下命令均输出 `BUILD SUCCESS`，用户端用时 3.489 秒，管理端用时 3.292 秒。[用户端日志](build-user.log) · [管理端日志](build-admin.log)

```powershell
.\mvnw.cmd -f csucampuscraft-user/pom.xml clean verify
.\mvnw.cmd -f csucampuscraft-admin/pom.xml clean verify
```

两个 JAR 中的全部 52 份模板和 8 份公共 CSS/JS 与工作文件逐字节相符。最终演示库使用项目的十表脚本初始化，MySQL 8.4.9 监听 63961，用户端和管理端分别监听 8080、8081。[JAR 哈希](jar-inputs.json) · [演示库及进程](attempt2/launches.json) · [运行环境](attempt2/environment.json)

## 冒烟观察

| 场景 | HTTP、页面与数据库观察 |
| --- | --- |
| 85 元到确认收货 | 清空教学账号的种子车，加入 2 本方格本及 1 盒毕业礼盒。确认页显示 85.00，提交得到 303 和 1 张主单、2 条明细。库存从 10/12 降至 8/11，两个商品版本各增 1，购物车清空。模拟付款、后台发货、本人确认收货后，主单依次进入 PAID、SHIPPED、COMPLETED。 |
| 评价与治理 | 本人评价成交商品，前台商品详情和 A11 都能读到评价。后台隐藏后前台不再显示，数据库状态为 HIDDEN。回复并恢复后，顾客可见原评价和商家回复。 |
| 收藏与地址簿 | 添加收藏后计数增加 1，移除后计数恢复，收藏页条目对应增减。新增地址设为唯一默认地址，结算页按 addressId 正确预填姓名、电话、详细地址。 |
| 个人中心与密码 | 个人中心、改密页面返回 200。测试结束时库中种子密码散列与执行前相符。 |
| 再来一单与取消 | 再来一单返回 303，购物车中有 2 种、3 件。用该车另建待支付订单后取消，方格本返库 2 件、礼盒返库 1 件，两行版本各增 1，第二单状态为 CANCELLED。 |
| 后台与访问边界 | A02、A04 的 stockAlert=LOW 和 A11 均返回 200。游客访问 /account、/favorites、/orders 均 302 到本端登录页。已登录的收藏 POST 缺 CSRF 时返回 403，收藏数不变。 |

订单号、库存与版本明细见 [DB 摘要](attempt2/db-summary.json)。逐次请求和对应断言分别在 [HTTP 记录](attempt2/http.jsonl) 与 [检查记录](attempt2/checks.jsonl)。

## 浏览器与 DOM

六个新页面均返回 200 并带有 motion.js。真实 Edge 从两端服务访问六页，分别验证系统 reduce 与禁用 JS 时的可见内容和动效挂点。首页字标 full 时长 620ms，calm 为 310ms。主题切换、双端登录账号 chips、相册键盘切换及结算地址快捷填入均通过。补充的离线 Edge 控件夹具单独检验了主题动效回调发生异常时的原逻辑回退。[页面实测](attempt2/browser.json) · [补充控件检查](interaction-check.json)

与 P1 的 52 个模板按元素顺序和所在表单核对，共检查 1,499 个受保护元素、2,624 个非视觉属性和 46 个表单。业务 data-*、id/name、th:action/th:field 等绑定缺失或改名为 0，非视觉属性意外新增为 0，文本、元素顺序和表单归属差异为 0。两个公共布局各引入一次 motion.js，全模板新增 146 处视觉 data-ef-* 属性。[逐文件选择器报告](selector-preservation.json) · [动效挂点](template-hooks.json) · [CSS 与脚本合并检查](asset-merge-check.json)

## 失败记录及范围

首轮浏览器检查打开了同一会话的结算页，服务端随之替换确认令牌。脚本随后使用先前的令牌下单，收到 409。保留了 [首轮结果](attempt1/result.json) 与 [HTTP 记录](attempt1/http.jsonl)。第二轮使用新隔离库和同一对 JAR，在浏览器检查结束后重读确认页并提交最新令牌，完成全链路。

受保护的 308 个 P1 业务源码、构建输入及素材等文件与第一父提交相同，双方历史证据共 8,366 个原始 Git 文件对象保持一致。main 及远端源分支均保留原提交。未跟踪的启动指南 DOCX 仅核对哈希，未加入本轮提交。证据以独立本地提交归档，受测版本以本页开头的双亲提交为准。[范围核对](source-scope.json)

两轮隔离数据库与应用均已停止，核对目录身份后清理了临时数据。详见[清理记录](cleanup.json)与[冒烟证据脱敏检查](privacy-check.json)。
