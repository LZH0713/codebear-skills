# 04 · LED 镜子独立站：Google Ads、Merchant Center（GMC）与转化衡量实战手册

> 专属场景：美区 LED 化妆镜独立站日预算 `$5–$20` 小预算测款期 + 姐妹站 130 天 PMax 账本 + Standard Shopping（`wall_cordless_led` / `tabletop_led`）双黄金档 + Zadro/Simplehuman 竞品 Search 实盘复盘。

---

## 一、冷启动渠道选型与出价模型铁律

### 1. 小预算（`$5–$20/天`）死守「Standard Shopping + Manual CPC」
- **0 转化期远离 PMax**：缺少 `≥30` 个真实购买转化信号前，PMax 极易把 `70–85%` 预算倾泻在廉价 Display / YouTube / 探索频道，且招来机房假加购污染像素。
- **姐妹站 130 天 PMax 真实账本教训**：总花 `$772` / `1,194` 击 / CPC `$0.65` / `19` 单（CVR `1.59%`）/ AOV `$33.86` / ROAS `0.83`。
  - **tCPA 经典失败模式**：混合价位目录里，tCPA 只优化单次转化成本不看金额，算法天然把钱全砸给 `$28–$34` 低价低毛利款。
  - **正确出价演进**：Standard Shopping 用 **Manual CPC + 产品组按价位/毛利分层出价**；PMax 必须 **Maximize Conversions（无目标）**起步，满 `30` 单/30 天后切 **tROAS（`200%` 起步）**，绝不用 tCPA。
  - **诊断亏损三因子**：先拆 **CPC（买贵没）× CVR（站行不行）× AOV（卖的是不是低价货）**。每次点击收入与盈亏线差 `2.6×` 时，靠调出价补不上，必须动货盘/站点。
- **Standard Shopping 起盘 4 必做**：
  1. 关闭「搜索网络合作伙伴」，只勾选纯 Google 搜索网络；
  2. 地理位置选目标国 + **定位选项改为「仅所在地（Presence）」**（默认「所在地或兴趣」会漏海外流量），同时显式**排除周边英语邻国**（如投美国必排除加拿大，实测曾捕获温哥华付费泄露）；
  3. 仅保留高毛利核心产品组，低价凑单品与「所有产品中的其他所有产品」均设为**已排除**；
  4. 第 0 天埋入**四层否定词护栏**：
     - 第一层（完全匹配超泛单字词）：`[mirror]`、`[makeup mirror]`、`[vanity mirror]`；
     - 第二层（平台/线下商超/白嫖词组）：`"amazon"`、`"walmart"`、`"target"`、`"temu"`、`"ikea"`、`"wayfair"`、`"home depot"`、`"lowes"`、`"marshalls"`、`"tj maxx"`、`"ulta"`、`"dollar tree"`、`"free"`、`"cheap"`、`"used"`、`"diy"`；
     - 第三层（配件与错配规格）：`"replacement"`、`"parts"`、`"bulb"`、`"repair"`、`"hardwired"`、`"plug in"`（无线款专排）、`"shaving"`、`"handheld"`、`"travel"`、`"trifold"`、`"3x"`/`"5x"`/`"15x"`/`"20x"`/`"50x"`（只留本站在售倍数）；
     - 第四层（美区小语种防渗漏）：详见下方 §3。

### 2. 竞品品牌词 Search 截流现实复盘（勿当主流量引擎）
- **实盘验证**：以 `$5/天` Manual CPC 上线 3 组精准/词组 Search（`AG1 Zadro` `$1.55`、`AG2 Simplehuman` `$1.65`、`AG3 无品牌无线壁挂` `$1.45`、全套 0 商标 RSA、49 否词），结果：
  - `AG1` / `AG2` 连续多日 **`0` 展示**（或仅 `1` 展），`AG3` 放量后首波 `3` 击均价高达 **`$1.44`**（烧 `$4.32` 落地分类页 0 点击商详页）；
  - 竞价洞察证实：`amazon.com` 展示份额 `83.16%`、重叠 `91.30%`、`100%` 排名压制，我方展示份额 **`< 10%`**、绝对页首 **`0%`**。
- **结构根因**：
  1. 竞品商标严禁写入广告文案与落地页（仅可做关键词）→ 质量得分天然偏低 → 同出价 Ad Rank 完败于品牌方与 Amazon；
  2. `xx alternative` 等长尾词多被标「搜索量较低」，且导航意图强；
  3. 当单品毛利仅 `$15–$25` 时，`$1.44` CPC 落地分类页在数学上无法回本，应果断止损。
- **可用场景**：竞品词仅适合作为高毛利款（毛利 `$40+`）的辅助补刀，且直接落地对应单品/定制对比落地页，绝不可在 `$12/天` 预算里拆成 2 系列 4 组稀释火力。

---

## 二、Merchant Center（GMC）与 GLA 插件 9 大工程排雷

1. **前后台标题与主图分离（不加出价 CTR 翻倍）**：通过 mu-plugin（如 `lw-gla-feed-boost.php`）重写推送给 GMC 的 `title`，在**前 70 字符**塞入核心购买意图词根（供电 + 安装方式 + 尺寸 + 倍数 + 数显），并为**全部在投颜色变体**映射 100% 无牛皮癣文字的高清场景/净版首图（实测 CTR 从 `0.92% → 2.21%`），`link` 直指规范 `.html?attribute_pa_color=...` 消除 `301` 跳转。
2. **`customLabel0` 三层分组 & UI 文案误导**：按 `高毛利主力` / `跟跑款` / `排除款` 分组给价。注意 Google Ads 中文界面常把主动排除的 SKU 占比简写为 *「XX% 产品被拒登」*——**先查 GMC 后台是否 `0` 报错，再查 Ads 诊断是否为「已排除商品组」**，勿误慌。
3. **54 条 `[description] blank` 报错**：WooCommerce 变体描述存在 `_variation_description`（不是 `post_excerpt`），必须同时补齐父品正文与变体 `_variation_description`。
4. **孤儿 `publish` 变体僵尸清理（`DOING_CRON` 法）**：父品已设为 `draft` 但子变体仍为 `publish` 时，会继续同步到 GMC 吃广告费。正确清法：用 Woo 钩子将子变体改 `draft` + `_wc_gla_visibility = dont-sync-and-show`，再带 `DOING_CRON` 跑通 ActionScheduler 删除队列，确认 `_wc_gla_google_ids` 清空且全库孤儿数为 `0`。
5. **强制全量重推 GLA**：`gla_update_all_products_last_sync` 在 0 条同步时也会刷新。真强制重推用 `as_schedule_single_action(time(), 'gla/jobs/update_all_products/create_batch', [1], 'gla')` + `wp action-scheduler run`。
6. **运费拒登 & 静态 `brand` 映射**：
   - `missing_shipping_no_account_shipping_exist`：补齐 US Shipping Zone 后直接写入 `wp_gla_shipping_rates`（含 `free_shipping_threshold`）并触发 `gla/jobs/update_shipping_settings/process_item`；
   - 变体不认 `product_brand` 分类法时，`WCProductAdapter::get_source()` 默认分支接受纯字符串，可直接向 `wp_gla_attribute_mapping_rules` 插入 `attribute=brand, source=<BRAND>, category_condition_type=ALL`。
7. **促销与明价同步对齐**：GMC 启用 `Promotions` 可在购物卡展示 `15% off` 徽章；若部分 SKU 切换为不叠券纯明价，**务必同步编辑 GMC 活动促销过滤条件移除这些 ID（叠加 `customLabel0 不包含` 双保险）**，防止卡片标折而结账无折被拒审。
8. **三项必检常识**：
   - 新开 GMC 商家展示名常默认为 `Account 27Oct26` 占位符，务必改成正式品牌名；
   - Google 已于 **2025-07 废除手动美国销售税配置**（按买家地址自动算税），不要再花时间找 `/mc/taxsettings`；
   - Google Ads 商品表「价格」列常显示正价而非 `salePrice`（属后台展示口径，实测 `WCProductAdapter` 会正常发双价）；Ads 冒泡「不符合条件」与 GMC「审核中」常不同步，按「Ads 状态行 → GMC 四格汇总 → GMC 通知」3 步确认，仅 `Disapproved > 0` 时动刀。

---

## 三、跨时区排期、低价西语渗漏与 PMax 避坑

### 1. 破解 GMT+8 账户「凌晨烧光陷阱」（冬令时标准双黄金档）
国内/香港主体 Google Ads 时区永久固定 `GMT+08:00`（北京时间 0 点重置日预算 = 美东中午 11:00 上班摸鱼洪峰）。小预算不配排期会在 `00:00–03:30` 被白天随手比价流量抽干，错过真正成交高峰（美东晚 `19:00–00:30`）。

| 北京时间 (`GMT+8`) | 对应美东时间 (EST) | 开关 | 出价调整 | 策略作用 |
| :--- | :--- | :---: | :---: | :--- |
| **`00:00 – 04:00`** | 中午 `11:00 – 15:00` | 开启 | **`-35% ~ -45%`** | 低价捡漏，严防凌晨抽干预算池 |
| `04:00 – 08:00` | 下午 `15:00 – 19:00` | 关闭 | — | 蓄水（预算加厚后优先补开此档） |
| **`08:00 – 13:30`** | **晚上 `19:00 – 00:30`** | **开启** | **`0%`（满血）** | 把 60–70% 预算打进美国家庭晚间剁手档 |
| `13:30 – 24:00` | 凌晨 `00:30 – 11:00` | 关闭 | — | 砍掉美区半夜失眠低质点击 |

*(注：进入美国夏令时 EDT 后整体提前 1 小时校准；日预算放大至 `$25+/天` 后优先补齐美东下午 `15:00–19:00` 档。)*

### 2. 低价压出价后的「美区西语/葡语渗漏」
Standard Shopping 无系列级搜索语言开关。当手动 CPC 压到略低于英语核心词均价时，系统会低价塞入美国拉美裔西班牙语/葡语搜索词（如 `espejo`、`tocador`、`maquillaje`、`espelho`），全英文高客单站几乎 0 转化。
- **固定动作**：每次下调 CPC 后 24h 内必看「搜索字词报告」，出现小语种词根立刻加词组否词，并将主力高 CTR 产品组微调 `+$0.08~$0.12` 回到英语词竞价线。

### 3. PMax 实操 4 避坑（未来达标重启时用）
- 向导页默认出价是「尽可能提高转化价值」，冷启动需手动切「尽可能提高转化次数」；
- 首日未填 **Search Themes（~15 条高意图词）+ 竞品域名 Custom Segment** 会导致首日 2× 预算空烧宽泛流量；
- 广告效力（Ad Strength）从 Poor 修到 Average/Excellent 需补齐 5 条描述 + 6 条附加链接（Sitelink 的描述行 1 与行 2 **必须成对填或全空**，硬限制：链接文本 25 字符、每条描述 35 字符）+ 三比例视频；
- 2024 年底起 PMax 已支持系列级否定词与共享否定词列表（对 Search 版位强生效，Shopping 侧偏信号引导）；发布时常遇 WebAuthn Passkey 弹框（自动化跨进程不可点，需人工 Touch ID 配合）。

---

## 四、转化衡量层、Limited 徽章机制与服务端增强转化

### 1. GA4 不可逆初始化红线
建 Property 第一步就设为 **国家=US、时区=Los Angeles、币种=USD**（创建后时区永久不可改）；取消勾选「Google 产品与服务数据共享」可跳过冗长数据处理条款弹窗。

### 2. 彻底吃透「符合条件（受限）/ 缺少主要转化操作」徽章机制
- **实盘验证结论**：只要系列继承「账号默认目标」，**账号默认目标集合中的任意一个目标下出现 `0` 个主要操作（Primary）**，整个系列就会挂上 `受限 / 缺少主要转化操作` 徽章（哪怕那是 `Begin Checkout` 且当前 0 订单！）。
- **两条铁律**：
  1. `Purchase` 目标下**只保留 1 个主要操作**（如带动态金额、Count=Every 的 GLA purchase），其余重复/历史购买动作降为次要（仅观察）；
  2. 纯观察目标（`Add to Cart`、`Page View`）必须**移出账号默认目标**（保留为次要）；所有留在账号默认目标里的目标（如 `Purchase`、`Begin Checkout`）**必须各留 ≥1 个主要操作**。
- **零代码配加购观察**：写代码前先看 Ads 转化向导的 **Suggested Events**，Site Kit 已将 Woo `add_to_cart` 路由到 `AW-` 标签，一键 Accept 即可生成次要观察动作。
- **区分 0 单正常态 vs 配置错误**：首单未出前，购买操作显示 `需要注意` 或网页诊断页为空属正常，先核对创建日期与数据库实单数，勿反复乱删重建。

### 3. 服务端 SHA-256 增强转化（Enhanced Conversions）部署 SOP
- **暗坑**：仅在 Ads 后台打开增强转化不够，**GLA 插件本身不注入 `user_data`**。
- **解法**：在 `mu-plugin` 挂 `wp_head` **优先级 1**（早于 GLA purchase 事件排队），**严格限定仅在 `is_wc_endpoint_url('order-received')` 输出**：
  - 邮箱 `trim(strtolower($email))` 后服务端 `hash('sha256', ...)`；
  - 电话标准化（缺 `+` 号补 `+1`）后 SHA-256；
  - 内联 `gtag()` 占位队列防加载竞态；
  - 确认 Ads 后台已接受「客户数据条款」（注：GLA 仅对 EEA/UK/CH 默认 `denied`，美区默认 `granted` 可直接生效）；
  - 上线前必跑 `php -l`，上线后 curl 首页（200）并 grep 商详页确认 `user_data` 绝不泄露到感谢页之外。

### 4. 投放验证期红线与必查诊断指标
- **验证期禁动**：7 天验证期或 GMC 促销审核期内，严禁批量改价/改自动券/改 URL slug；
- **防盲区必查 4 项**：除了点击/CPC/CTR，必须把 **Search/Shopping 展示份额（IS）、因预算/排名损失的 IS、竞价洞察（Auction Insights）、GSC 近 28 天排名** 纳入每周例行检查——它们决定了你该「调页面」还是「换战场」。
