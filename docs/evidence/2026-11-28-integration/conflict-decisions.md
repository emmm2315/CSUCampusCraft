# D1 合并冲突取舍

受测合并提交为 `853f663b728c6fb683ce6646e0b82c53a7e0cfc9`，第一父提交为 P1 的 `3f17d311542e5704844c2e9e60dcd95a2d4c93ce`，第二父提交为动效的 `47aa0a2020af4841b8485a0a4431390c646a1f9e`。共同静态版基线为 `db87f1edb56962867868a72f650dcd4f7c6c2fa5`。

| 冲突文件 | 业务及视觉取舍 |
| --- | --- |
| 用户端 static/css/app.css | 保留静态版公共样式 1,061 行及 P1 新增的 459 行，随后接入动效分支的 117 行。商品相册、评价、状态条、专题及表格继续使用 P1 样式，公共动效使用已有时长、曲线和媒体查询。 |
| 管理端 static/css/app.css | 与用户端按同一顺序合并，交付的两份 CSS 字节一致。新增的 28 个根动效变量与 P1 新增的根变量没有重名。两端追加片段对按钮背景与文字颜色的局部覆盖各有选择器作用域。 |
| 管理端 templates/home.html | 保留控制台五项计数、运营概况、低库存与评价治理入口。控制台标为 console，计数使用 number，指标卡及管理入口使用 stagger，运营区及管理入口面板使用 reveal。 |
| 管理端 templates/login.html | 保留管理员演示账号 chips 和登录字段，登录面板加 reading/reveal，失败消息加 notice。 |
| 用户端 templates/checkout/index.html | 保留地址簿入口、常用地址快捷填入、收货字段与确认令牌，商品清单和配送区使用 reveal，明细行使用 stagger，成交金额使用 number。 |
| 用户端 templates/login.html | 保留顾客演示账号 chips 和原登录表单，登录面板与错误提示沿用动效分支的 reading/reveal/notice。 |
| 用户端 templates/orders/detail.html | 保留确认收货、逐商品评价、再来一单及取消表单。订单概况和操作区使用 reveal，明细使用 stagger，金额使用 number。取消与确认收货均保留原生 details、summary 及 .order-cancel-confirmation 类，并加 data-ef-disclosure。两个面板都由现有 motion.js 识别。 |
| 用户端 templates/products/detail.html | 保留收藏、评价及键盘可选相册缩略图。商品主区使用 reveal，相册及评价列表使用 stagger，价格与字段错误分别使用 number、notice。 |

六份冲突模板从 P1 原文出发添加视觉属性，按元素、类、原属性逐项检查，覆盖动效父分支的 34 个原有挂点。六份新增页面也沿用 P1 的元素结构。去掉上述 12 份模板本次增加的视觉属性及收藏空态的 ef-notice 类后，文本与 P1 对应 Git 文件逐字节一致。

| P1 新页面 | 动效落点 |
| --- | --- |
| U10 专题企划 | showcase，礼盒和各专题主区 reveal，专题内商品卡片容器 stagger。 |
| U11 心愿单 | reading，卡片容器 stagger，价格 number，空态使用 data-ef-notice 和 ef-notice 类。 |
| U12 个人中心 | reading，汇总区、资料表单与账户资料面板 reveal，统计项容器 stagger。 |
| U13 地址簿 | reading，已存地址区与新建表单面板 reveal，地址列表 stagger。 |
| U14 修改密码 | reading，密码表单主面板 reveal。账户三页均保留已有错误提示及字段反馈。 |
| A11 评价治理 | console，筛选区和结果列表 reveal。P1 以 article 卡片显示每条评价，stagger 加在既有 .ef-review-list 列表容器，其直接子项逐条入场。 |

**自动合并检查。** 两端 app.js 保留图片回退、防重复提交、pageshow 恢复，以及 P1 的相册键盘和点击切换、地址快捷填入、登录账号 chips。主题按钮将原主题切换委托给 runTheme，视觉增强不可用时仍执行同一主题逻辑。两端 theme.js 在绘制前读取主题与当前 URL 的 motion 参数，motion.js 与动效父提交一致。两端布局保留 standard / light 初始属性，先读 theme.js，再按 defer 顺序加载 motion.js 和 app.js。用户端保留专题企划、心愿单和个人中心，管理端保留评价治理入口。
