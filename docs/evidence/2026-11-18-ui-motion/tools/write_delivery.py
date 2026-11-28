from pathlib import Path
import json,hashlib,html
S=Path(__file__).resolve().parents[1];E=S/'delivery';r=json.loads((E/'result.json').read_text(encoding='utf-8'));n=r['final_attempt'];b=json.loads((E/n/'browser/result.json').read_text(encoding='utf-8'));doc='603acb953727c000211155692e556761845a7561d8df049eff9aa3fd94f86945'
rows=[('01-home-entry','首页入场','600ms条 / 420ms线 / 620ms字标；第二行+140ms'),('02-list-stagger','首屏记录错开','320ms，38ms档，上限index7'),('03-button-wipe','按钮擦入','280ms mech，按压100ms'),('04-row-hover','记录行悬停','3px色条200ms / 6px位移250ms'),('05-theme-reveal','主题圆形揭幕','400ms mech；无API用200ms opacity'),('06-error-notice','真实登录错误提示','280ms黄旗，无抖动'),('07-real-submit-state','真实POST提交态','原提交guard；pending斜纹，303后恢复'),('08-disclosure-open-close','取消确认展开/关闭','280ms / 180ms，箭头180ms')]
table='\n'.join('| '+title+' | '+desc+' | ['+name+'.webm]('+n+'/browser/media/'+name+'.webm) |' for name,title,desc in rows)
text=f'''# CSUCampusCraft — 终末地风格动效增强

最终受测代码：`{r['tested_ui_sha']}`（`feat/ui-motion`）。静态版基线 `db87f1edb56962867868a72f650dcd4f7c6c2fa5`；冻结 main `e2bdeb9df9cc7888383ef7afa28d5fbe94f29696`。最终新库验收为 **{n} PASS**：基础回归240项、浏览器129项均0失败。后续文档/证据单独提交，提交SHA见Git历史与最终交付回复；受测代码不随该提交改写。

## 范围与契约

双端8份CSS/JS资产、42份模板，共50份代码文件，见[文件清单](ui-code-files.txt)。新motion.js负责一次首屏编排、交互反馈和可选主题/折叠增强；app.js只给原主题点击接入可选视觉hook，原2769字节图片回退/表单防重IIFE完整保留。原busy/恢复、localStorage/aria、错误摘要聚焦及导航aria-current保留。

[选择器报告](contracts/selector-preservation.json)对main及静态版分别核对46份模板，原业务data-*、id/name、Thymeleaf绑定、form method缺失/改名均为0，原文本及footer保持。**业务DOM契约未变。** [范围报告](contracts/scope-preservation.json)证明Java、SQL、POM/Wrapper及7738个历史证据文件未改；[JAR条目报告](contracts/jar-business-preservation.json)核对user222/admin217个类及依赖条目无变化。

未跟踪启动指南 `docs/CSUCampusCraft-启动指南-TRAE.docx` 未修改、未暂存、未提交；前后SHA-256均为 `{doc}`。最终仅保留这份原有未跟踪文件；main未改，不push、不合并。

## 环境、构建与运行输入

JDK21.0.12.1（`JAVA_HOME=C:\\Users\\Starmetor\\.jdks\\ms-21.0.12.1`）、根Wrapper Maven3.9.16、MySQL8.4.9。最终独立数据库端口`{r['private_mysql_port']}`，UUID`{r['private_mysql_uuid']}`；用户端8080/管理端8081。SQL/JDBC UTC，页面北京时间。版本、端口、PID与监听归属见[{n}环境记录]({n}/result.json)、[versions]({n}/versions.txt)、[listeners]({n}/listeners.jsonl)。

实际构建命令：`./mvnw.cmd -f csucampuscraft-user/pom.xml clean verify`、`./mvnw.cmd -f csucampuscraft-admin/pom.xml clean verify`（PowerShell用`.\\mvnw.cmd`）。4031提交两端实际clean verify均退出0 / BUILD SUCCESS；[构建来源](diagnostics/build-provenance.json)如实记录23:12的构建执行与后续attempt5–7复用同字节JAR，最终轮没有冒称重新执行Maven。[user原日志]({n}/build-user.log)、[admin原日志]({n}/build-admin.log)。

- user JAR SHA-256：`{r['jars']['user']}`
- admin JAR SHA-256：`{r['jars']['admin']}`
- 211份运行输入及摘要：[{n}/runtime-inputs.sha256]({n}/runtime-inputs.sha256)，运行首尾稳定；两端独立打包，新增资源均在JAR内。

## 动效与可比较画面

[离线媒体索引](media.html)包含三对U01/U02/A02 1366视口before/after及八段WebM。视频来自真实Edge CDP帧，按实际时间用本机MediaRecorder编码；附原时间、帧哈希和关键帧。通常编码960×540，实际页面视口见每段JSON。没有合成替代UI或虚构状态。八段共457249字节；原始时序不等于容器时长，单帧不单独证明运动。

| 场景 | full时序 / 触发 | 新录短片 |
| --- | --- | --- |
{table}

首屏并行编排，最晚第二行`140+620=760ms`；列表最晚`7×38+320=586ms`，940ms清理临时类。calm时长/位移减半（620→310ms），38/100/140ms偏移固定、45ms预留。屏外内容从一开始可见，滚动不重播；错误摘要与当前焦点优先。summary保留原标签布局及即时hover，增强面板和箭头；本轮未启用可选跨页快门。

第7片使用原生同值购物车POST，650ms最低测试传输等待；只读submit观察经binding回传状态，独立CDP原帧证明真实pending中“处理中…”斜纹可见，之后真实303/newdoc busy0。该观察器只用于工具，不进入产品、不拦submit或改变字段。预检原帧/时间线见[{n}/busy-preflight/result.json]({n}/busy-preflight/result.json)。

## 业务、降级与响应式结果

[{n}/checks.jsonl]({n}/checks.jsonl)、[HTTP]({n}/http.jsonl)、[逐POST七表摘要与差异]({n}/db-writes.jsonl)、[前后业务归一对照]({n}/before-after-business.json)均来自本轮新库。

| 覆盖项 | 实际观察 |
| --- | --- |
| 85元主线 | 清车→2×18+49→确认85→303下单，1主单2明细；库存10/12→8/11、version各+1、清车及徽标0；模拟支付后后台发货，U08 SHIPPED |
| 身份 / 错误 | 禁用后旧会话302且重新启用不复活；游客302、他人订单404、A10缺版本409、CSRF403；失败分支零写入 |
| 控制台 / 快照 | 五项计数与SQL一致，订单成交明细保留；前后业务归一结果一致 |
| 浏览器批次 | 同值POST/登录/折叠等整个批次七表摘要不变；主线后为录制重新加入2 SKU/3件，不把录制夹具徽标3冒充下单后徽标0 |
| reduce | 初始/动态关闭CSS及WAAPI，主题即时切换；真实mousedown仍transform none、0运行动画；内容保留 |
| 无JS / 失效资源 | 真正禁用JS，键盘原生登录及同值表单均303；390宽内容可见。motion.js加载失败仍完整可见 |
| 响应式 | U01–U09/A01–A10共57样本、双端400/403/404/409/500共30样本；1366×768、1920×1080、390宽均无文档横向溢出；另4空态 |
| 视差 / 触屏 | 桌面极值x5.96/y5.88px、scrollWidth=innerWidth=1366，离开复位；触屏无视差且主按钮静态黄 |
| 布局偏移 | 87样本最大观测CLS `{r['max_recorded_cls']}`，不宣称恒为0 |

完整浏览器断言、full/calm时序、API降级与no-JS结果见[{n}/browser/result.json]({n}/browser/result.json)。[独立源码审阅](source-review/independent-review-memo-final.md)、[焦点帧审阅](source-review/audit-visual-focus.json)、[媒体审阅](source-review/audit-final-media.json)分别说明模拟/实帧观察边界。实测浏览器为本机Edge，移动端为浏览器模拟；未做其他浏览器实机、完整屏读/全站WCAG认证，也未重跑冻结STEP13的所有并发用例。

## 失败记录、隐私与清理

原尝试与工具均保留：[分类表](diagnostics/failure-classification.json)。attempt1是新跑静态版PASS；attempt2的38ms浮点余数误判、attempt3在303后误采busy、attempt4未处理导航Promise拒绝、attempt5/6导航屏障旧world读取，均作为工具错误保留。另同4ca JAR的reduce真按压1px属于真实视觉缺陷，4031修复；最终轮按压静止已新验。未覆盖旧失败记录或旧证据。

[敏感扫描](verification-final-scan.json)与[原527证据文件复核](manifest-verification.json)通过；原Cookie/CSRF/确认值及完整收货资料不归档，画面拍摄前作仅取证用遮挡。[清理记录](cleanup/cleanup.json)PASS：7个本轮datadir按绝对路径、UUID、PID/创建时间核对后删除，受测监听为空；其它服务不全局处理。

原捕获路径`verification/evidence/attemptN`映射到本目录`attemptN`，其余索引项目放`diagnostics/`；原JSON中的源路径保留。原哈希不改，新增总`artifacts.sha256`直接哈希写盘字节；本目录`* -text`并另验Git staged blob。完整原有文件哈希清单使用无损gzip，解压前后校验见[compression.json](contracts/baseline/compression.json)。交付产物不含私有runtime目录。UI规范只更新动效章节，README只加一句，业务规格和历史台账保持。
'''
(E/'README.md').write_text(text,encoding='utf-8')
video=''.join(f'<section><h2>{html.escape(title)}</h2><video controls preload="metadata"><source src="{n}/browser/media/{name}.webm" type="video/webm"></video><p>{html.escape(desc)}</p><a href="{n}/browser/media/{name}.json">原帧与时序</a></section>' for name,title,desc in rows)
pairs=''.join(f'<section><h2>{page} · 1366×768</h2><div class="pair"><figure><img src="attempt1/browser/{page}-before-1366.png" alt="{page} 静态版"><figcaption>before</figcaption></figure><figure><img src="{n}/browser/{page}-after-1366.png" alt="{page} 动效版落定"><figcaption>after</figcaption></figure></div></section>' for page in ['U01','U02','A02'])
(E/'media.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CSUCampusCraft 动效证据</title><style>body{margin:0;padding:24px;background:#f4f4ef;color:#171717;font:16px/1.6 system-ui,sans-serif}main{max-width:1280px;margin:auto}section{padding:20px;background:white;border-top:3px solid #171717;margin:24px 0}h1{font-size:28px}h2{font-size:20px}video,img{display:block;width:100%;max-width:960px}video{background:#171717}figure{margin:0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}a{color:#171717;text-decoration-thickness:2px}a:focus-visible{outline:2px solid #171717;outline-offset:4px}@media(max-width:600px){.pair{grid-template-columns:1fr}}</style><main><h1>CSUCampusCraft // UI MOTION</h1><p>受测4031e435 · 原生浏览器实帧 · 无自动播放。详细结论见 <a href="README.md">README</a>。</p>'+video+'<h1>Before / After</h1>'+pairs+'</main></html>',encoding='utf-8')
(E/'root-tools-notes.md').write_text('Root metadata inspection initially used Python system-default GBK and raised UnicodeDecodeError while reading UTF-8 browser JSON. It was rerun with explicit UTF-8; no product/evidence bytes were mutated by that failed read. Git read-only commands required the existing authorized repository escalation; no product failure was inferred.\n',encoding='utf-8')
print('README and offline media index generated from final PASS')
