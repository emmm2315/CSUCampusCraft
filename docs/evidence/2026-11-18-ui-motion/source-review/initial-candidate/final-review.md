# 冻结输入 CSS / JS 关键风险复查

- 复查方式：只读源码、Git 提交间差异、资产 SHA-256；未修改仓库或正在验收的运行输入。
- 受测提交：`4ca022377b6a698b5fde66579b5792701fbce1b9`。
- 两端 `app.css`：`cd71aae9c33426b65c29454f13632964bbaa39d1b1d67935df29ef31ecbe18b8`。
- 两端 `motion.js`：`80d478262e876daaaaf5a8166d240275c5c66fca71f8a1cf756aa2f1ae58d367`。
- 本报告是源级复查，不替代真实浏览器的 CLS、可见性、合成层、HTTP 或业务验收。

## 结论

新增动效未发现尺寸、位置、间距等布局属性补间，未发现无操作触发的无限装饰循环；原图片回退和表单提交状态 IIFE 精确保留。发现一处基线遗留的 reduced-motion 瞬时按压偏移，应按用户“全部静止”的严格口径核对。已只在 stage 准备最小补丁，尚未发布。

| 风险 | 源级观察 | 结论与边界 |
| --- | --- | --- |
| 动画触发布局 | 新 CSS keyframes 只写 `transform`、`opacity`、`clip-path`；WAAPI 只写 `opacity` / `clipPath`；无 width/height/top/margin/padding 补间 | 未发现布局补间。表格 6px 留白是首份 CSS 中的静态值；实际溢出与 CLS 仍需浏览器确认 |
| 折叠面板布局 | 只动画内容 opacity/clip-path；open 在展开前/关闭完成时变更 | 属原生 disclosure 的操作终态布局变化，无 height 动画。关闭期间 inert，缺 API 即走原生 |
| 无触发循环 | 唯一 `infinite` 是 `.ef-motion form.is-submitting [data-submitting-control]::after` 的提交纹理；没有 setInterval 或常驻 requestAnimationFrame | 仅真实提交状态循环；旧 pageshow reset 逻辑不变。视差 rAF 只由 pointermove 请求，离开/减少动效/pagehide 清理 |
| reduced-motion | 新 CSS 动效均在 no-preference；reduce 全局动画/过渡关闭；JS 不启用 ef-motion，动态 change 取消 intro/theme/details、恢复 inert、清视差 | 新动效取消路径完整。下列基线 active 偏移需最小补丁 |
| 无 JS / JS 失败 | 原模板内容默认可见；html 无 ef-motion 时动画/过渡关闭；首屏入口有 940ms fail-open；焦点进入时清相应遮罩 | 不以 JS 控制业务可用性；无 JS 表单流程仍由服务器处理。真实禁 JS 验收由验收代理完成 |
| 旧 JS 业务逻辑 | db87f1e→冻结提交的 app.js 差异仅主题 click 外包 once callback；原 2769 字节图片/表单 IIFE 原字节保留；storage/aria/nav/error-focus 原逻辑保留 | 新 motion 模块不发送请求，不序列化表单，不 submit；唯一新增 preventDefault 用于 summary 本地开关 |
| 主题快速重入 | 每次点击先 flush 上次未执行的 once callback；next 在实际 apply 时计算；generation 隔离旧 ready/finished 回调 | 已通过确定性合成 VM；真实圆形揭幕、焦点和浏览器差异仍由验收代理检查 |

## 唯一发现：reduce 下的基线瞬时按压偏移

`csucampuscraft-user/src/main/resources/static/css/app.css:175`（管理端同字节）原有规则：

```css
.button:active, button:active, input[type="submit"]:active { transform: translateY(1px); }
```

该规则在媒体查询外。reduce 虽没有 animation / transition，按住按钮仍会瞬时位移 1px。它来自静态版基线，并非新 keyframes；严格“全部静止”要求下仍应清除。此次不修改冻结输入，也不把源级发现写成已实测产品失败。

仅 stage 的候选：`motion-runtime/patch-reduce/app.css`，SHA-256 `19a9d4b4e5b554bda7bec4ee0783d8e7ebf44fe0a441d9c30be73b2fd7c8296c`（94444 字节）。它只追加：

```css
@media (prefers-reduced-motion: reduce) {
    :is(button, .button, input[type="submit"], .ef-btn, summary.button):active {
        transform: none !important;
    }
}
```

仅覆盖 reduce + active 的按钮/提交/summary，不重置 skip 链接、装饰定位、页面布局等静态 transform。补丁是否发布由主代理结合真实按压复现决定；发布后需以新输入记录复测。

## 保留取舍

- summary 保留原生即时高对比 hover，只做箭头与内容面板动画，避免镜像文字与箭头几何冲突。
- 38ms 错开、140ms 第二行编排偏移保持规定节奏；calm 减半时长/位移，完整揭幕终态保持覆盖。
- 不启用可选的跨文档 View Transition，避免与同文档主题 root 揭幕冲突。
- 旧 CSS 中的 background-color/color 过渡定义保留于原字节；本轮实际按钮和导航在 ef-motion 下由新 transform/none 规则覆盖，新动效未增加颜色补间。模板没有 input[type=submit] 控件。

## 检查产物

- `motion-runtime/static-audit.json`：17 项候选静态检查通过。
- `motion-runtime/theme-vm-result.json`：16 项确定性主题状态检查通过。
- 独立审查代理的 `docs-work/audit-review.md`：另一轮旧业务前缀、资产一致性与真实 app click VM 复核。
- 以上结果不能独立证明真实 CLS、所有中间帧对比度或业务回归通过。
