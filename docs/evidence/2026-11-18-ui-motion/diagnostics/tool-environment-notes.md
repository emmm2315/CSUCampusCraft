# 工具环境记录

首次在受限执行环境启动 Edge 编码器自测时失败；原错误只出现在工具控制台，未保存完整 raw stderr，不能当作产品失败或声称原 raw 已归档。随后在授权环境使用相同 recorder 自测成功，见 `codec-selftest/codec-selftest.json`。自测中的黑方块为编码工具样张，不是产品动效证据。

`reduce-press-attempt2/` 是主验收自动停服后才启动独立浏览器导致的 `ERR_CONNECTION_REFUSED`，按 TOOL_ERROR 保留。

`evidence/attempt2/` 的 FAIL 是工具将浏览器113.99999999999999ms与38做整数余数比较，误报错开。保留原 raw；下一版工具使用1e-5ms误差。

`reduce-press-probe-attempt2/` 是重新启动同 SHA/JAR纯GET登录页后的真实产品观察：reduce按下仍translateY(1px)，按FAIL保留；无业务数据库访问或写入。

后续工具失败分类与最终复测见 `failure-classification.json`。attempt3–6原始失败均保留；最终以attempt7为准。build时间与复用来源见 `build-provenance.json`，不声称attempt7重新调用Maven。
