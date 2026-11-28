# D7 本地交付合并与复验

记录日期为 2026-11-28，时区为 Asia/Shanghai。D7 在本地 main 合并后独立构建，以全新的十表演示库复验关键交付路径。最终证据提交只含交付记录、README 当前阶段及保存证据原始字节的 Git 属性。

## Git 核对

- 从 `feat/integration-final@ef155fcfdbbccc75fa46e29e7892c07f4c04abb1` 预检。 `git fetch --all` 退出 0。工作区仅有原未跟踪启动指南，前后 SHA-256 一致。
- 合并以 `git merge --no-ff feat/integration-final -m "merge: deliver P0+UI+motion+P1 integrated version"` 执行，退出 0，无冲突。复验时 main 为 `ef5ea0e77bc9fbd07d16ba9311a9eed2ce033197`，父节点依次是 `e2bdeb9df9cc7888383ef7afa28d5fbe94f29696` 和 `ef155fcfdbbccc75fa46e29e7892c07f4c04abb1`。
- 合并后 `git diff --name-status feat/integration-final..main` 输出为空，树对象均为 `6e0c8d0ea0c5369fa0b3ca48c9f220408da7466f`。D1 的合并及归档和 D2–D6 共七个登记提交都可从 main 到达。[引用记录](git-refs.json) · [合并日志摘录](merge-summary.log) · [提交图前 25 条](graph-25.txt)
- 最后的 D7 记录提交与以上运行 SHA 分开。可用 `git log -1 -- docs/evidence/2026-11-28-release` 查出证据提交。远端及源分支保留原引用，未推送。

## 双端构建

固定 Microsoft JDK 21.0.12.1、Maven Wrapper 3.9.16。预检及合并后都从仓库根目录执行 `mvnw.cmd -f csucampuscraft-user/pom.xml clean verify` 和 `mvnw.cmd -f csucampuscraft-admin/pom.xml clean verify`，四次退出 0 且均为 BUILD SUCCESS。

| 阶段 | 用户端 | 管理端 | 命令、时间和产物摘要 |
| --- | --- | --- | --- |
| 集成分支预检 | [构建日志](pre-user-build.log) | [构建日志](pre-admin-build.log) | [记录](pre-build.json) · [工具链](pre-toolchain.log) |
| main 合并后 | [构建日志](main-user-build.log) | [构建日志](main-admin-build.log) | [记录](main-build.json) · [工具链](main-toolchain.log) |

main 的两端 JAR SHA-256 依次为 `546cc51f8259d51c96c207a89611482a2e95493fa0038ca2f14be697e1b9b8a7` 和 `49204ffb73aa380a9664719ee57834acbbb1667f2f770600dd2a8a05af37e697`。

## 实测结果

导入当前 `database/02-schema-with-demo.sql`，使用全新的 MySQL 8.4.9 私有数据目录。MySQL 端口 62963，用户端 18080，管理端 18081，仅监听回环地址。实际 10 张表和 42 项启用的 CHECK，与演示行数均吻合。双端从本次 main 构建产物启动，运行 JAR 的哈希与构建记录逐项一致。[运行环境、端口和 PID](environment.json) · [实际结构与行数](smoke/sql.jsonl)

| 抽验 | 实际观察 |
| --- | --- |
| 85 元主线 | 清车后加入两件 18 元商品和一件 49 元礼盒。订单 `CSU-cc706cb03e8fe704319a4640995ed0f0` 为 85.00 元，支付成功、后台发货、用户确认收货并提交评价。最终订单为 COMPLETED。两件商品的最终库存分别为 8 和 11，重复收货保留首次完成时间。 |
| 扩展功能 | 收藏及取消、地址预填、五大专题、再来一单均通过。A11 隐藏评价后前台不可见，官方回复并恢复后重新显示。 |
| A02 运营 | 五项基础与六项运营独立对照 SQL。按低库存上架、售罄上架、已发货、已完成、可见评价、可见未回复评价顺序，本次六项实测为 1、3、2、3、5、3。六张卡片对应页面可读。 |
| 拒绝分支 | 游客 302、缺 CSRF 403、他人订单 404、旧购物车版本 409。被拒写请求对照的十表摘要一致。 |
| 浏览器 | 首页、登录及扩展页面返回 200，双端缺失商品页面按契约返回 404 并渲染。双端 `motion.js` 返回 200 并执行。浅色 → 深色 → 浅色，刷新保留选择。专题 390 px 与系统减少动效抽验通过。 |

业务冒烟有 161 项断言、74 次 HTTP、36 次业务 SQL 和 2 次结构 SQL。Edge 浏览器有 92 项断言、13 次页面观察和 6 张已核看截图。[冒烟结果](smoke/smoke-result.json) · [逐项断言](smoke/checks.jsonl) · [HTTP](smoke/http.jsonl) · [SQL](smoke/sql.jsonl) · [浏览器与截图清单](browser/browser-result.json)

两端 Java 及 MySQL 进程均退出，私有数据目录已清除，三个端口无残留监听。浏览器已关闭。冒烟记录敏感模式零命中。[清理记录](cleanup.json) · [敏感扫描](smoke-sensitive-scan.json)

## 文档和 Word

合并树的 README、实验报告、答辩脚本与源码的初始化、迁移、启动及演示路由一致。交付文档的 458 条本地路径或锚点全部通过，另抽样 501 条证据引用，全部可定位。扫描留下的旧状态表述已有历史注记或属于原始证据。Word 由 python-docx 1.2.0 打开，ZIP 成员完整，含 347 段、2 表、1 节，字节与 D6 排版通过文件一致。README 本轮增加的两处链接均指向本归档。[文档与 Word 核对](documents-and-word.md) · [逐项核对与哈希](documents-and-word.json) · [README 新入口](release-readme.json)

## 交付文件和既有证据

| 阶段 | 证据与交付 |
| --- | --- |
| D1 联合集成 | [集成与冲突处理](../2026-11-28-integration/README.md) |
| D2 数据库 | [新库及旧库升级](../2026-11-28-db-migration/README.md) |
| D3 P1 和扩展 | [TST-36 / TST-41–49](../2026-11-28-extensions/README.md) |
| D4 P0 全量 | [39 条、8 类并发、5 类故障回滚](../2026-11-28-p0-regression/README.md) |
| D5 最终界面 | [截图、录屏、可访问性与关键链路](../2026-11-28-ui-final/README.md) |
| D6 文档 | [发布验收矩阵](../../测试与验收用例.md#当前发布验收矩阵) · [实验指导书](<../../实验一 CSUCampusCraft 校园文创商店实验指导书.docx>) · [实验报告](../../实验报告.md) · [答辩脚本](../../答辩演示脚本.md) |
| D7 本地交付 | [当前阶段、构建与初始化](../../../README.md) · 本目录的 Git、构建、冒烟、文档与清理证据 |

D7 是合并后的关键抽验。D4 全 P0、并发与注入覆盖和 D2 的旧库迁移仍按各自证据中的受测 SHA 解读。本人复核限于原签署范围，组员互评未实施。真实支付、物流、生产部署与性能、其他浏览器及实机移动端均不属于 D7 验证。
