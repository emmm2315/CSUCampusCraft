# D2 · 七表开发库升级与十表新库实测

2026-11-28，在独立 MySQL 8.4.9 实例上分别运行新库导入和旧库升级。两端使用同一对集成版 JAR，57 项断言通过。应用代码基线为 `219955fd833f1f5545d58560bda53ef492e10f36`，旧库脚本取自 `origin/main@e2bdeb9df9cc7888383ef7afa28d5fbe94f29696` 的 `database/02-schema-with-demo.sql`。受测三份 SQL 的原始字节 SHA-256、JAR SHA-256 见[运行输入](attempt1/environment.json)。

## 数据库复现

| 操作 | 实际结果 | 证据 |
| --- | --- | --- |
| 新空库执行 02 | 原七表按账号、分类、商品、相册、购物车、主单、明细顺序为 4/15/60/100/10/10/20 行。地址、收藏、评价分别为 4/5/4 行 | [表与行数](attempt1/new02-summary.json) |
| 独立空库执行 01 | 十表定义与 02 一致，约束、排序规则、索引列与顺序一致 | [结构库](attempt1/structure01-schema.json) · [演示库](attempt1/new02-schema.json) |
| 用旧版 02 建七表库并备份 | mysqldump 成功。将 52,927 字节的备份还原到独立 schema，七表按主键排序的全字段摘要与备份前一致 | [还原对照](attempt1/backup-summary.json) · [迁移前数据](attempt1/legacy-data-before.json) |
| 对七表库首次执行 03 | 十表、42 项生效的 CHECK。原七表逐表行数与全字段摘要一致，新增三表均为 0 行 | [迁移前结构](attempt1/legacy-before-schema.json) · [迁移后结构](attempt1/upgraded-after-schema.json) · [迁移后数据](attempt1/upgraded-data-after.json) |
| 对已有业务和扩展数据的库再执行 03 | 各扩展表各有 1 行测试数据。命令退出 0，前后十表结构、行数与全字段摘要完全一致 | [重复执行及服务器提示](attempt1/repeat-migration.json) · [重跑后结构](attempt1/repeat-after-schema.json) |

七表原有 35 项 CHECK，地址表新增 3 项，收藏表 0 项，评价表 4 项，共 42 项。三张表分别有 1、2、4 个外键。比对包括 `SHOW CREATE TABLE` 和 `information_schema` 里的 CHECK 子句及启用状态、外键动作、索引列序及唯一性。比较建表语句时只忽略由数据量决定的下一个 `AUTO_INCREMENT` 值。03 重复运行时，MySQL 返回三条 1050 表已存在提示，以及既有 `TINYINT(1)` 声明的 1681 显示宽度弃用提示。[结构对照](attempt1/schema-comparison.json) · [源文件 DDL 对照](ddl-comparison.json) · [实际执行的 03 脚本](03-migration-extension-tables.sql)

## 双端构建与 HTTP

从仓库根目录分别执行以下命令。JDK 21.0.12.1、Maven 3.9.16，两端均输出 `BUILD SUCCESS`。[用户端构建日志](attempt1/build-user.log) · [管理端构建日志](attempt1/build-admin.log)

```powershell
.\mvnw.cmd -f csucampuscraft-user/pom.xml clean verify
.\mvnw.cmd -f csucampuscraft-admin/pom.xml clean verify
```

MySQL 端口为 51177，用户端和管理端分别使用 8080、8081。第一次连接新库，停止两端后用同一对 JAR 连接升级库。[实例标识](attempt1/database-identity.json) · [两次启动记录](attempt1/launches.jsonl)

| 连接的库 | 访问结果 |
| --- | --- |
| 新库与升级库 | 用户首页 U01、心愿单 U11、个人中心 U12、地址簿 U13、管理控制台 A02 和评价治理 A11 均为 200。两端登录成功均为 303。 |
| 升级库 P0 页面 | 商品列表/详情、购物车、结算页、两端订单列表/详情均为 200。结算前在隔离库内通过购物车表单清理原车并加入有效商品，操作均返回 303。 |
| 管理端路由核对 | 管理端已有 A11 路径为 `/reviews`，两库均返回 200。在升级库已登录管理员会话中额外请求字面路径 `/admin/reviews`，返回 404。 |

36 条 HTTP 记录中，24 条为 200、11 条为 303、1 条为上述 404。数据保留的比较点在购物车操作之前，重复执行的比较点在三表写入测试数据之后。[HTTP 记录](attempt1/http.jsonl) · [逐项断言](attempt1/checks.jsonl) · [执行结果](attempt1/result.json)

## 清理和校验

结束后，两轮应用进程与临时 MySQL 均已退出，测试端口已释放，独立数据目录及含数据的备份已清理。证据保留行数、摘要与结构元数据。准备工具时曾遇到本机一套 Python 缺少 HTTP 客户端的情况，在建库前切换到可运行的解释器，实际迁移与应用验证见 attempt1。[清理记录](attempt1/cleanup.json) · [运行记录脱敏检查](attempt1/privacy-check.json) · [归档文件 SHA-256](artifacts.sha256)

日常升级时，按[项目 README 的旧库升级步骤](../../../README.md#路径-b--保留已有七表开发数据)先备份，再运行 03。遇到手工建立过的同名表时，`IF NOT EXISTS` 会跳过该表，须用[数据库设计](../../数据库设计.md)核对其结构。
