# 双端动效复核

录屏采集于实际运行的本机 Edge。每段 WebM 编码使用实际页面的 CDP 帧与采集时间，随片 JSON 记录时序、帧摘要与触发点。关键帧 JPEG 来自同一次采集。遮罩在浏览器绘制前生效，涵盖收货、联系方式及凭据输入。

| 场景 | 文件 | 视频像素 | 采集时长 | 不同画面帧数 |
| --- | --- | --- | --- | --- |
| U01 首页入场 | [01-home-entry.webm](01-home-entry.webm) | 960×540 | 1900 ms | 47 |
| A03 可见记录错位入场 | [02-list-stagger.webm](02-list-stagger.webm) | 960×540 | 1900 ms | 40 |
| U01 搜索按钮擦入 | [03-button-wipe.webm](03-button-wipe.webm) | 960×540 | 1200 ms | 38 |
| A03 行悬停反馈 | [04-row-hover.webm](04-row-hover.webm) | 960×540 | 1200 ms | 30 |
| U01 主题揭幕 | [05-theme-reveal.webm](05-theme-reveal.webm) | 960×540 | 1400 ms | 23 |
| U04 真实登录错误提示 | [06-error-notice.webm](06-error-notice.webm) | 960×540 | 1800 ms | 46 |
| U05 按钮真实提交中 | [07-real-submit-state.webm](07-real-submit-state.webm) | 960×540 | 2100 ms | 59 |
| U08 订单操作折叠 | [08-disclosure-open-close.webm](08-disclosure-open-close.webm) | 960×540 | 1500 ms | 31 |
| U10 专题入口入场 | [09-topics-entry.webm](09-topics-entry.webm) | 960×540 | 1750 ms | 40 |
| U11 心愿单至 U12 个人中心入场 | [10-favorites-and-profile-entry.webm](10-favorites-and-profile-entry.webm) | 960×540 | 3200 ms | 79 |

系统减少动效静止帧为 U01、U05、U10–U14、A02、A11。各页内容完整，动画运行数为 0。真实提交中片段通过延时释放一次原生购物车请求观察提交态，响应为 303，释放后提交态消失。整个动效轮次的十表摘要一致。

全屏采样中的最长入场为 760 ms，最大已观测 CLS 为 0。浏览器请求拦截器未观察到外部资源请求。详细时序、主题持久化、降级和提交结果见同轮 JSON。
