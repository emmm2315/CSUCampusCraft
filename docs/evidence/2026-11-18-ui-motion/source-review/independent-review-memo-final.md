# UI 动效独立审阅 — 最终代码

绑定受测代码：`4031e435460fa04fbcba3508be0406d697f9cd2f`。源码从仓库实际物理构建输入只读取得，未改仓库、旧候选或历史证据。源级未发现剩余阻塞项；本结论不代替真实浏览器、HTTP/SQL、录制、reduce/no-JS、选择器与清理实测。

两端四资产共八文件字节一致：

| 资产 | 物理文件 SHA-256 |
| --- | --- |
| app.css | `19a9d4b4e5b554bda7bec4ee0783d8e7ebf44fe0a441d9c30be73b2fd7c8296c` |
| motion.js | `80d478262e876daaaaf5a8166d240275c5c66fca71f8a1cf756aa2f1ae58d367` |
| app.js | `8314bb3edfa92019dab7467a6e4d5df0c3e395342c68c953877b8e8a9609ee3e` |
| theme.js | `63ad8a7650d5493103a13a7b9d321d401b2042359d1a9ef2f7ef6946b7ae4298` |

独立检查：

1. **scope 9项通过。** 对不可变基线 `db87f1edb56962867868a72f650dcd4f7c6c2fa5` 检查原表单/图片IIFE、主题引导和原CSS前缀；新motion有界扫描无网络/提交原语；公共资产双端一致。LF/CRLF先显式归一比较代码；上表仍为未转换字节。八文件也与新提交Git blob归一后一致；仅app.js因Git换行规范化存在物理差异。对照见 `audit-final-bind.json`。
2. **实际源文件的确定性VM 9例通过。** 重新读取仓库app.js/motion.js，用真实click监听计localStorage提交及aria/label：两/三次快连点、VT调用前后异常、无API、ready/finished拒绝、动态reduce、旧回调晚到。每click恰一次提交；两次还原、三次切换。环境仍是API模拟，不冒充浏览器。见 `audit-theme-vm-final.json`。
3. **行为边界。** 视觉标签仅CSS `content:attr(data-ef-label) / ""`，不增加重复文字DOM，不改原aria-label；pointer-events:none。原表单防重、busy文案保存/恢复、图片回退、导航和摘要聚焦保留。details仅拦原summary、能力检测一次、关闭临时inert后恢复，未改表单/字段/提交。
4. **reduce补丁审查。** 相比`4ca0223`只在两份CSS各追加reduce下可按压元素`:active { transform:none!important; }`，取消旧静态版仍有的瞬时1px按压。选择器仅作用于reduce+active，不覆盖非active或非按钮层、skip-link，也不改事件。旧SHA备忘录与报告保留；实际按下前后差异由新attempt实测证明。
5. **明确取舍。** 默认静态可见，首屏之外不隐藏、不滚入重播，焦点/摘要优先；calm保留入场而时长/位移半，38/100/140ms偏移固定，45ms预留未用。summary不做标签擦入，保留原生文字/箭头几何与即时hover，仅面板/箭头增强。可选跨页面View Transition未启用，避免与主题根快照冲突。

已看旧attempt2首页/A03首帧：中文主标题、搜索表单、毕业入口和表格列/行号布局可读；单帧不证明动画时长、错开或最终reduce修复。新的after采样、focus中间帧及新库回归以最终实测证据为准。
