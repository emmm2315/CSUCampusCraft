# UI 动效独立源审阅

受测提交：`4ca022377b6a698b5fde66579b5792701fbce1b9`。本备忘录只证明所列源码检查和确定性 API 模拟；实际浏览器、HTTP/七表、媒体、reduce/no-JS 与清理由本轮新实测另行证明，不等同全 P0 结论。

两端各自打包的四份资产相同（共八文件），物理文件 SHA-256：

| 资产 | SHA-256 |
| --- | --- |
| app.css | `cd71aae9c33426b65c29454f13632964bbaa39d1b1d67935df29ef31ecbe18b8` |
| motion.js | `80d478262e876daaaaf5a8166d240275c5c66fca71f8a1cf756aa2f1ae58d367` |
| app.js | `8314bb3edfa92019dab7467a6e4d5df0c3e395342c68c953877b8e8a9609ee3e` |
| theme.js | `63ad8a7650d5493103a13a7b9d321d401b2042359d1a9ef2f7ef6946b7ae4298` |

- 独立 scope 9项通过：对不可变静态版基线 `db87f1edb56962867868a72f650dcd4f7c6c2fa5` 核对原表单/图片 IIFE、主题引导、原CSS前缀，四资产双端一致，新 motion 无网络/提交原语。Git LF 与工作文件混合CRLF先显式归一后比较代码；上述哈希仍为未转换的物理字节。比较器早期换行误判另记 `audit-scope-harness-adjustment.json`，不是产品失败。
- 真实 app.js 点击监听配 motion.js 的独立VM 9例通过：两/三次快连点、VT调用前后异常、无API、ready/finished拒绝、动态reduce、旧回调晚到。每click仅一次localStorage提交，aria与标签一致；两次还原、三次切换。此处“真实”指加载产品源文件，运行环境仍为确定性模拟，不冒充浏览器。
- label只用 `content:attr(data-ef-label) / ""` 生成视觉副本，不增加重复文字DOM；原字段、提交文案保存/恢复、aria-label与pointer命中保留。原焦点环及擦入层内对比环均保留。真实中间帧可读性由录制检查。
- 首屏默认完整可见；只初次视口入场，焦点/错误摘要优先，940ms清理临时类。reduce动态取消且不重播入场；无JS保留原生表单、summary、默认浅色。details支持能力只检测一次，关闭期间临时inert后恢复，无字段/提交改写。
- 按用户要求，calm仍入场但时长/位移减半；38/100ms错开和专属140ms第二行偏移保留，45ms仅预留。summary不做文字擦入，保留原生文字/箭头几何及即时hover，面板和箭头仍增强。可选跨页面 View Transition 未启用，以免争用主题根快照。

源码/提交逐文件绑定见 `audit-tested-bind.json`；详细检查分别见 `audit-source-scope.json`、`audit-theme-vm.json`。源级未发现剩余阻塞项；最终可交付结论须结合真实after结果和选择器报告。
