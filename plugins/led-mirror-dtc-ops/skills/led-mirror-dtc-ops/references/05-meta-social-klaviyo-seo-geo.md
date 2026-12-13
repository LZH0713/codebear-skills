# 05 · LED 镜子独立站：Meta 防封与首投复盘、WhatsApp、Klaviyo、SEO/GEO 与视频产线

> 专属场景：美区 LED 化妆镜独立站 FB 个人号封禁抢救、Meta 黑五高 CPM 止损复盘、对标 Fancii 镜子广告钩子、Klaviyo 2026 API 排坑、WhatsApp Business 迁移、WP+Make 自动社媒分发与 AI 镜子视频试点全实录。

---

## 一、Meta / Facebook 资产保命架构与封号应急

### 1. 杜绝单点故障（建户第 1 天必配）
- **事故教训**：唯一管理个人 FB 号被永久封禁（申诉驳回关闭）→ 关联 FB 主页连坐失效、Make.com 的**用户级 OAuth Token** 当场死亡。
- **资产保命四件套**：
  1. **双真人管理员**：BM 与 FB 主页始终配置 `≥2` 个真实身份的全权管理员；
  2. **给 Instagram 账号授予 BM 全权控制并开启 IG 2FA**：`business.facebook.com` 支持「使用 Instagram 登录」——实盘正是靠这一条在 FB 个人号阵亡后保住了整个 BM、Pixel 与 WhatsApp Business！
  3. **严禁触碰存活的系统级 CAPI Token**：WordPress `Meta for WooCommerce` 走商务系统令牌，个人号被封后 CAPI 与 Pixel 依然正常回传。**铁律：个人号被封后绝不要卸载、断开或重新授权存活中的 CAPI 插件**，一碰就死！
  4. **Make.com 优雅降级**：把失效的 FB/IG 模块从路由器断开但**留在画布上保留配置**，先保活 `Webhook → Pinterest` 链路，新号就绪后再拖回重连。
- **封号后复苏禁忌**：先用存活会话截全所有资产 ID；绝不立刻批建小号或反复提交身份证件；用匹配证件的真实账号先自然养号数日再受邀进 BM，稳定后再移除已封旧号切割关联风险。

### 2. FB 主页投流前 4 步加固（未做勿投广告）
1. 添加第二真人备用管理员（`Page Access`）；
2. **恶意评论隐藏词库**：开启脏话过滤 + 添加约 35 个欺诈/竞品黑评词（`scam/scammer/fraud/ripoff/counterfeit/knockoff/stole my money/trash product/avoid this seller` 等），**但刻意排除正常售后词（`refund`、`broken`、`defective`）**免得隐藏真实客诉引发拒付；
3. 限制发帖权限（`Profile and tagging` → 仅自己可在主页发帖）；
4. 绑定 WhatsApp 行动按钮（*暗坑*：需点号码旁 `Edit` 完成验证后 Save 按钮才变亮）。

---

## 二、Meta 首投实盘复盘（`¥176.77` 止损）与高 CTR 重启门禁

### 1. 实盘惨痛数据与三层归因
- **实盘结果（黑五 11-27 ~ 12-01，单组 3 条视频直投美区 Sales/Purchase）**：总展示仅 **`236`**，综合 CPM 飙至 **`¥749`（`$104`）**，第二轮冲至 **`¥1,113`（`$155`）**，总点击仅 **`1` 次（CTR `0.42%`）**、**`0` LPV**，单次点击成本 `¥98`（`$13.6`）是 Google Ads 的 `16–20` 倍，果断止损。
- **三层根因**：
  1. **账号池 + Q4 黑五拥堵（~60%）**：0 粉 0 贴白板主页 + 0 订单新广告户 + 叠加历史风控标记（前次封号 → 支付宝预付暂扣失败停户循环 → 48h 内触发人脸核验）+ 撞上全年最贵黑五周，还关闭了 Advantage+ 受众并手动裁剪版位；
  2. **素材硬伤（~30%）**：
     - **黑屏开头死刑**：某条视频前 `2.4s` 暗黑画面被算法和用户判为加载失败，3 秒完播仅 `17.9%`，CPM 惩罚至 `¥1,489`（`$207`），却吃掉了全组 `55%` 预算；
     - **「好看但 0 点击」AI 精致广告片**：另一条 3 秒钩子达 `39.3%`、均播 `6.0s`，却 `103` 展 `0` 点击——缺价格钩子、缺真人近景 `1X vs 10X` 实证、缺社会认同，在黑五遍地 40–60% Off 时全价片无点击理由；
  3. **小预算单组内卷（~10%）**：小预算塞 3 条视频导致第 3 条仅分到 21 展未获测试。

### 2. Meta 账单与 API 两条硬红线
- **严禁开通 CNY 支付宝预付户**：极易触发 `Temporary Hold Failed` 反复停户死循环（实盘靠绑信用卡为主付方式 + 英文 Account Quality 申诉才解）；新户一律选 **香港/美元（USD 建后不可改）+ 信用卡/PayPal**。
- **严禁新个人号建 Developer Live App 调 Graph API 发广告**：叠加账单审核，48 小时内直接触发人脸识别风控——冷启动一律老实走 Ads Manager UI + CSV 导出。

### 3. 重启 Meta 必过 4 道门禁 & 竞品高 CTR 公式（对标 Fancii 1,200 条广告）
1. **主页非白板**：先 `$0` 发满 **`≥5` 条自然帖/Reels**（同步发 IG Reels 与 Pinterest Video Pin）；
2. **浅层降 CPM 验池**：Q1 淡季用 `¥25–¥30/天` + **Advantage+ 全版位**跑 2 天互动/LPV，直到 CPM 压回 **`≤ ¥150–¥220`** 再测 Purchase；
3. **先跑再营销**：优先用 `$3–$5/天` 跑 30 天站内访客/加购再营销，再做冷流；
4. **重写前 3 秒钩子 + 强 Offer**（严禁黑屏与纯精美 AI 片）：
   - 认知颠覆：*"Your bathroom mirror is lying to you"*；
   - 甩锅环境：*"Your makeup isn't the problem. Your lighting is."*；
   - 具象痛点（最适 10X/30X 壁挂）：*"No more leaning over the sink. No more doing eyeliner from memory."*；
   - 分屏强对比：第 0 秒即「暗光/拖线/C 电池 → 无线 3 色温高清亮灯」+ 手部真实翻转实证 + 明确 Offer（`15% Off + Free US Shipping + 2-Yr Warranty` 或赠品/加购套装）。

---

## 三、AI 视频素材产线实战工艺（`pilot-01` 四死因 → v3 规格）

- **3 阶段 + 2 道人工门禁**：痛点研究（`research.md`）→ **Gate 1 拍板角度** → 分镜脚本（`storyboard.md` + `shots.json`）→ **Gate 2 拍板分镜** → `480p` 草稿抽帧质检 → 仅重跑失败镜头（绝不整批重跑）→ `1080p` 正稿 → `assemble` 三比例（9:16/1:1/16:9，约 `$5–$6/条`）。
- **`pilot-01` 四大不及格死因与修正铁律**：
  1. **换色灾难**：28s 内频繁切换玫瑰金/银/黑破坏产品认知 → **单条视频锁死单一 SKU 单一配色**；
  2. **前 5s 埋没产品 + AI 人脸违和**：改为**第 0–1 帧即产品本体**、手部持镜构图、避免大面积 AI 人脸；
  3. **空头承诺无实证**：讲 `10X/30X` 必须给真实特写镜面对比，首帧用真实商品图（i2v 锚定防形态漂移；暗→亮转场用成对暗/亮底图或实拍，prompt 写清双状态再用 ffmpeg `-ss` 精准裁掉噪点帧）；
  4. **叠字幕/黑首帧 Bug**：100% 后期烧字（prompt 加 `"no text, no watermark"`），字幕逐条淡入淡出防重叠；缺 `drawtext` 时用 PIL 预渲染透明 PNG 叠层；单帧 PNG 淡入必加 `-loop 1`、`atrim` 后必接 `asetpts`；
- **密集抽帧质检 & 版权红线**：用 ffmpeg `select+tile` 拼 5 帧联络表（变光镜头按 `0 / 0.5 / 1.25 / 2.5 / 4.5s` 密集抽帧，严检第 0 帧黑屏）；BGM 严格选用**免署名商用无版权曲库**（严禁 CC-BY 进付费广告），按平台要求申报 AI 生成。冷流素材达标基准：**3s Hook > 30%、Hold > 10%、CTR > 1%**。

---

## 四、Klaviyo 邮件自动化与双发件域（2026 实盘坑）

### 1. 双品牌发件域隔离 & 救出垃圾箱的「Activate 开关」
- 拆分为 **`hello.<domain>`（Marketing，Active）** 与 **`em.<domain>`（Transactional，Verified 备用）**——**域名类型建完不可修改**，选错只能另建新子域。
- Cloudflare 配 4 条 NS（`ns1–4.klaviyo.com`，**必须灰云 DNS Only**）+ 验证 TXT + `_dmarc`（`v=DMARC1; p=none`）；避开已被占用的 `send.` 等子域。
- **关键坑**：用共享发件域直进 QQ/主流垃圾箱；自定义域即使 Verified 也**不会生效**，直到手动点击 **`Activate`**——点击后立刻直进收件箱。CAN-SPAM 底部必须留真实合规英文地址（后台 `Contact information`）。

### 2. Klaviyo 2026 新账户 API 两大坑与双写留资链路
1. **无直写同意端点**：`/api/profile-subscriptions*` 在多个 revision 均返回 `404`，写 profile 的 `subscriptions` 返 `400`。**正确解法**：先建 Profile（遇 `409 Conflict` 取 `errors[0].meta.duplicate_profile_id`）→ 再调 `POST /lists/{id}/relationships/profiles/` 入列表驱动 Flow（页面显示 `Never subscribed` 仅属展示层不影响列表 Flow；需要 `Started Checkout` 时接入官方 Woo 插件）。
2. **`page[size]` 硬上限为 `10`**（传 `20` 报 `400`）。API Key 存 `wp-config.php` 常量，只给 `lists` + `profiles` 读写权限即可。
3. **防踩三坑**：
   - 先核对 Welcome Flow 绑定的 **List ID**（默认是内置 `Email List`）再配 API，对不上会静默丢人；
   - **区分两种 Flow 节奏**：Welcome Series = **`No re-entry` + Day 0 / Day 3 / Day 7**；Abandoned Cart = **`Allow re-entry` + 1h / 24h / 48h**，绝不混用；
   - REST 留资接口自动挂券后，**必须清空 Woo 运费缓存**（`WC()->session->set('shipping_for_package', [])` + `calculate_shipping()` + `calculate_totals()`），否则车内旧商品不重算免邮；限流推荐 `5 次 / 30 分钟`（清限流删 `wp_options` 里 `_transient_lw_rl_%`，Docker 内 `REMOTE_ADDR` 为空会导致按 IP 拼键删除失败）。
   - *自动化备注*：Klaviyo 邮件详情表单藏在 **Shadow DOM** 内，需递归遍历 `shadowRoot` 配合原生 setter 填值。

---

## 五、WhatsApp Business、SEO/GEO 与 Make.com 自动分发

### 1. WhatsApp Business 实操要点
- **显示名用品牌名+品类**（如 `Brand Mirrors`），与域名/邮箱 1:1 对齐建信任，真人署名放在聊天话术里；禁全大写、禁 `"Official"`、禁表情/URL；改名需重审务必一次写对。
- 同号迁移：备份 → 安装 WhatsApp Business → 短信迁移 → 立刻设 6 位 2FA PIN → 补齐 5 件套资料与快捷回复（`/moq` `/leadtime` `/custom` `/faq`）+ 商品目录（价格与官网 100% 一致）。
- **防封纪律**：实体 SIM 卡 + 专用常驻机 + 静态住宅 IP + 零第三方群发工具；封号 72h 内走官方申诉。
- **否决独立 WA 落地页**：单屏孤立页像钓鱼站，简介直链官网与 `/custom-mirrors/`（注：`wa.me/<username>` 不可靠支持 `?text=` 预填，仅手机号链接支持）；对美区 C 端买家，Email 为主客服，WA 降级辅助。

### 2. 新站 SEO 现实认知 + 外链/微网红破局
- **实盘教训**：2 个月新域名、外链近零时，写满 14 篇英文长文（含 `best lighted makeup mirror` 等大词），Googlebot 正常抓了 1,500 次，15 天自然搜索却仅带来 **`2` 位真人**——头部词被 Wirecutter / Amazon / Walmart 垄断，新站 6–12 个月打不动。
- **破局换打法（借别人的流量）**：
  1. **美区微网红寄样飞轮**：寄 `10–15` 位 `2K–15K` 粉美妆/熟龄护肤（`45+` 打 `10X/30X` 刚需）小博主（单件成本约 `¥220`），一鱼三吃：自然 Reels/TikTok 曝光 + 真实买家实拍评 + 可投流授权 UGC；
  2. **评测榜单站外链投稿 + 社群真实参与**：给 `best wall mounted mirror` 类导购站寄样争榜单外链（Simplehuman 35–40% 自然流量的真正来源）；在 Reddit `r/MakeupAddiction` / `r/Renters` 等合规参与免打孔讨论；
  3. **长尾商业对比 + 博客转化卡**：对比文（如 `Zadro vs Simplehuman`）内嵌带图、价格、核心卖点与金色 CTA 的可视化商品卡（`.lw-blog-cards`），提升读后进 PDP 点击率。

### 3. WP 定时发布 + Make.com 免费自动分发 + 技术 SEO/GEO 坑位
- **管线架构**：WP 定时文章 → `lw-social-webhook.php` → **Make.com**（免费版每篇仅耗 **4 ops**，每月 1,000 ops 可发 250 篇）→ FB Page + IG + Pinterest。
- **8 个必避工程坑**：
  1. **系统级 `wp-cron` 守护（必加）**：靠访客触发的伪定时极易晚点/漏发，在宿主机 `crontab` 配每 10 分钟触发本地 `wp-cron.php`，发布时间校准美东晚 `20:00 EST` / 美西 `17:00 PST`（北京时间 `09:00 CST`）黄金档；
  2. **WP-CLI 设封面图**：部分版本无 `wp post thumbnail set`（静默失败），直接写 `wp post meta update <id> _thumbnail_id <att_id>`；
  3. **CLI 发帖 Hook 竞态**：`wp post create --post_status=publish` 在写入封面图前就触发了 `transition_post_status`，导致 webhook 跳过——CLI 建文后需补齐 meta 再显式触发 `lw_social_webhook_fire(<id>)`；
  4. **Make 别选错 Mailhook**：接收 HTTP POST 必须选 `Custom webhook`（不是带 `@` 的 `Custom mailhook`）；
  5. **未跑完向导的 RankMath 输出空白**：未完成 Setup Wizard 前先用轻量 `lw-blog-head.php` 保底输出确定性 meta/OG/FAQPage JSON-LD；
  6. **`robots.txt` 分组覆盖大坑**：只要单独写了 `User-agent: Googlebot` + `Allow: /`，就会**完全丢弃 `User-agent: *` 的所有 Disallow**，导致 Googlebot 狂扫 `/?add-to-cart=` 进结账！必须在每个显式爬虫组里重复写 `/cart/`、`/checkout/`、`/?add-to-cart=`、`/wp-admin/`；
  7. **封堵 `wp-sitemap-users-1.xml` 泄露后台登录名**：从 `robots.txt` 移除 `wp-sitemap.xml`，用 mu-plugin 禁用 `users` 与空 `product_brand` provider（实测 `/wp-sitemap-users-1.xml` 返 `404`）；XML 统计 URL 用 `grep -o ... | wc -l`（单行压缩 XML 用 `grep -c` 永远返 `1`）；
  8. **Pinterest & GEO 顺手红利**：在静态模板与 WP 双端挂 `p:domain_verify` 认领域名，自动生成 `pinterest-catalog.tsv` 每日同步实时价格 Product Pins，每篇博客配 `1000×1500` (2:3) 对比信息图；审计 Cloudflare AI 爬虫规则，放开搜索引用型机器人（`OAI-SearchBot`、`PerplexityBot`、`Google-Extended`）并维护 `llms-full.txt` 抢占 AI 导购推荐。
