# 06 · LED 镜子独立站：服务器日志脱水验真、HPOS 订单实证与 AI 协同运营工程纪律

> 专属场景：美区 LED 化妆镜独立站连续 40+ 天每日广告复盘、多起假流量/假攻击误报平反与多会话浏览器自动化排坑实战。

---

## 一、服务器原始日志 6 层脱水验真法（拒绝被假数据忽悠）

任何新独立站前 2 个月，第三方分析面板（GA4/插件统计）与共享 Nginx 日志都充斥着高比例噪声。必须建立以**独立 vhost 原始日志（`/var/log/nginx/<site>.access.log`）**为准绳的纯净漏斗口径：

### 1. 必洗的 6 类假流量（全为实盘踩过的真案例）
1. **站主自测与自有产线 IP 白名单**：
   - 将站主家庭宽带、代理出口 CIDR、服务器自身回环 IP、IPv6 前缀固化进 `AGENTS.md` 白名单；
   - *真实平反案例*：曾把站主自家代理出口与自家生图产线 `2,695` 次/天请求误判为「外部黑客持 key 滥用 + RCE 注入」并连挂数日 P0 告警，核对白名单后彻底平反。
2. **已知爬虫与搜索引擎/AI 抓取 UA**：
   - 强剔除 `meta-webindexer`、`facebookexternalhit`（实测 1 小时内刷出 `314` PV 伪装成爆品页）、`Claude-SearchBot`、`Amzn-SearchBot`、`Google-InspectionTool`、`Pinterestbot`、`AdsBot`（`2607:f8b0::/32`）及常规扫描 UA。
3. **🚨 Meta 自有机房审核/预览伪装浏览器（极隐蔽！）**：
   - **实盘踩坑**：初版日志分析报 Meta 带来 `23` 位「加载全套静态资源的真浏览器访客」，二次查 IP 归属才发现 `34` 次请求来自 **Meta 自有机房 `2a03:2880::/32`**（广告审核与链接预览无头浏览器，UA 伪装普通手机且完整加载 CSS/JS/图片！），剔除后真实 Meta 访客仅 **`1` 人**。
   - **规则**：流量统计脚本必须同时按 ASN/IP 前缀剔除平台审校机房（`2a03:2880::/32`、`66.249.*` 等）。
4. **Google Storebot / 渲染引擎「假加购进结账」**：
   - Google Merchant Center 自动验价爬虫会真实点击加购按钮走 `add_to_cart → /checkout/` 流水线以核验最终价格与运费——这是**良性 Merchant 信号**，绝不可计入真实买家加购数！
5. **零静态资源伪造访客与采集器波**：
   - 仅请求 HTML（如 `/blog/*` 或首页+分类页扫链）却 `0` 加载本站 `.css`/`.js`/图片资源的 IP，一律归为爬虫/监控采集器（实测曾制造单日 `163 PV` 假博客爆发与 `159` 虚高独立 IP）。**纯净真人定义 = 剔除上述黑/白名单后，且同 IP 加载过本站静态资源。**
6. **旧 `gclid` 唤醒**：
   - 浏览器标签页恢复或历史书签会携带几天前的旧 `gclid` 再次访问，不算当天新广告点击——对比当日本时段 Ads 计费点击时须核对 `gclid` 首次出现日期，报告时坚持**双分母口径**（Ads 计费点击 vs 独立真客 IP）。

### 2. 从原始日志读懂「真实购买温度」
单页静态站无站内二跳 ≠ 秒退！原始日志里藏着极高价值的微转化信号：
- **触发页面底部懒加载图片（如买家实拍图/对比表图）**：证明访客真实滚读到页面中底部；
- **跨时段全套图片 `HTTP 304` 缓存命中**：同一买家下班回家连 Wi-Fi 二次复看回头客；
- **同家庭 IP 出现 iMessage / 社交原生链接预览抓取**：买家把商品链接发给伴侣/家人商量购买；
- **解读**：只要有这些微信号却 `0` 加购，说明**流量精准、页面没挂，卡点一定在价格/运费/交付时效/信任背书或同屏亚马逊比价**。

---

## 二、订单真值口径（HPOS）与数据核查纪律

### 1. WooCommerce HPOS 查单铁律
- 现代 WooCommerce 默认启用 **HPOS（High-Performance Order Storage）**：
  - `wp_posts` 里只有 `post_type='shop_order_placehold'` 占位行（status=`draft`）；
  - **旧 SQL `SELECT * FROM wp_posts WHERE post_type='shop_order'` 会永远漏掉全部真实订单！**
  - **唯一真源**：直查 **`wp_wc_orders`**（字段 `id, status, total_amount, payment_method_title, billing_email, date_created_gmt`）及行项目表 `wp_woocommerce_order_items`；更新状态一律用 `$order->update_status('completed', $note)`，严禁 `wp post update`。
- **日志侧实时下单信号链**：
  - `POST /?wc-ajax=add_to_cart` = 真实加购；
  - `update-item` = 改数量；
  - `wc-ajax=ppc-sdk-v6-client-token` = PayPal 支付拉起；
  - **`POST /wp-json/wc/store/v1/checkout` = 订单创建信号**（看到即查 `wp_wc_orders`）。
- **首单履约提示**：Woo 原生「订单已完成」邮件不包含追踪号字段——单量小期将追踪号写入「给客户的订单备注（Customer Note）」，放量后上免费物流追踪插件（如 AST）写入邮件模板；同时核验首单后 48h 内 Ads `Purchase` 转化回传是否准确无重复。

### 2. 数据复盘与勘误 5 条反乌龙纪律
1. **截图钱数必须放大核对数量级**：实盘曾把缩略图 `$92.24` 误读为 `$932.24`，推导出整套「CPC `$4.57` 失控」的假结论写进两份战略文档，直到复核原图才翻案。任何关键财务数字必须用第二数据源交叉核验。
2. **Google Ads 表格日期默认是「今天」**：读历史表现前先手动切至「过去 7 天 / 30 天」，核查完成后恢复「今天」防下次误看。
3. **外部教程与 AI 审计结论都有保质期**：动手前先查官方现行状态与源码（如 GMC 美区税费 2025-07 已废除、PMax 2024 年底已支持系列级否词、CF 免费版已开放 Cache Rules）。
4. **验证假阳性规避**：
   - `fullPage` 整页截图遇到 sticky header 会拼接出「重复多个导航栏」假象，务必用分段视口截图 + DOM 计数验真；
   - 移动端横向溢出必须在真实 `390px` 视口 headless Chromium 验证；
   - Google Pay 按钮仅在绑定过钱包的浏览器渲染，裸环境不显示不代表没开启；
   - Cloudflare 盾对裸 `curl` 返 `403 cf-mitigated: challenge` 属 WAF 正常工作，不是站点挂了。
5. **维护「动态勘误记录」**：一旦推翻历史认知（如白名单平反、Meta 机房 IP 剔除、产品实重更正），立即回写上游文档与 SOP，防止错误前提在后续会话无限传播。

---

## 三、AI 协同运营与自动化工程纪律

### 1. 单一真相台账（`TODO_CHECKLIST.md` + `AGENTS.md`）
- 全站所有运营、投流、建站、运维、内容任务与战略拍板统一收口至根目录单一 `TODO_CHECKLIST.md`（不另建平行待办表）。
- **自动回写铁律**：每轮只要发生实质改动或业务拍板，必须在回复前同步刷新时间戳、店铺快照与条目状态；**仅实盘验收通过才勾 `[x]` 并附客观实证，绝不提前打勾**。

### 2. 多会话隔离浏览器与静默自动化铁律
- **独立自动化 Profile（如 9223 端口隔离）**：主浏览器（9222）留给站主日常办公；AI 操作 Google Ads / GMC / Clarity 等后台一律走无广告拦截器的独立 Profile + 命名 daemon（避免扩展插件强断 Ads 登录态、避免多店账号 Cookie 互踢，且严禁全局 `pkill` 误杀其他会话）。
- **零抢前台窗口**：新建标签必传 `background=True`，切换必传 `activate=False`，严禁 `activateTarget` / `bringToFront`；点 `_blank` / `window.open` 前先注入拦截 Hook 转后台打开；结束后 `finally` 只关闭本次新建的临时标签页。
- **Google Ads / Klaviyo SPA 操控 4 条硬经验**：
  1. Angular/Material 吞掉 `el.click()` → 用 AX 树或 `getBoundingClientRect` 定位后发真实坐标点击 `click_at_xy`；
  2. 严禁硬编码截图 DPR 缩放比（`1.16× / 1.3× / 2×` 会漂移）→ 查 `Page.getLayoutMetrics` 或直接用 CSS 坐标；
  3. React/Angular 输入框必走 `HTMLInputElement.prototype` 原生 value setter + 派发 `input`/`change`/`blur` 事件；
  4. **所有后台配置改动（暂停系列、调出价、加否词、排地区、改 GMC 促销）必须执行硬刷新（`ignoreCache=true`）或另开干净后台标签复核持久化状态**——未硬刷验收不算完成！

### 3. 跨主题终极元教训
1. **判定逻辑看源码，不要猜**：读插件源码 5 分钟解决的问题，盲试能浪费半天。
2. **第三方数据与上游物料不可全信**：供应商图、参考站、平台 UI 简写文案、外部榜单全都可能图文不符，一律实测。
3. **改完配置必做多视口、多身份（尤其隐身游客）复验**。
4. **控制实验胜过脑补**：用 WARP 模拟外部陌生 IP 测 `403 → 429` 接力、用真 390px 复现录屏路径、用独立读库脚本回读验真——实证永远压倒猜测。
