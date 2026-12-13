---
name: lotmi-ozon-ops
description: Lotmi（Ozon Global）中国跨境卖家全链路冷启动、100分满分商品基建、价格指数翻绿与低风险破零运营实战工作流：涵盖 rFBS/OGL-GLS 实重核价与 Ozon 免费补贴（-11.7%）精准翻绿算账、仓库备货提速（5d→2d）与自动促销 30 天底价锁防穿底、Yandex/Ozon 俄语西里尔 SEO 与 3:4 安全区俄语信息图首图、原生 3:4 双视频（8.4s 静音封面 + 20s 有声 PDP）与 R2 中性路径镜像俄语 PDF 解锁侧边栏筛选、搜索专用 CPC（2,000 ₽/周起步 + 72h 止损）与手动 mode=fast 评价收集（规避 23% 托管 CPO 与 mode=first 陷阱），以及 browser-harness 全后台静默巡检、双店防串店隔离与 Lotmi 实时数据 API 速查。凡用户要求"运营/诊断 Lotmi 或 Ozon Global 店铺"、"算 Ozon/GLS 跨境定价与翻绿价"、"做 Ozon 100 分商品卡/俄语首图/3:4 视频/俄语 PDF"、"拉 Ozon 流量/加购/订单/价格指数数据"、"在 Lotmi 开 CPC 广告或收集评价"时使用。
---

# Lotmi（Ozon Global）俄区跨境实战运营 Skill

> **适用范围**：Lotmi / Ozon Global 中国跨境卖家后台（`https://seller.lotmi-market.com`，支持单店或多店隔离运营）。  
> **核心理念**：**算清实重与平台补贴再定价 · 100 分全栈俄语基建打底 · 先借绿标与 48h 发货拿自然流 · 小火单品搜索 CPC + 零预充评价破零 · 全程后台静默零干扰巡检**。

---

## 一、6 阶段实战地图（按场景直接跳转深度参考）

| 阶段 | 核心目标 | 深度参考手册 |
| :---: | :--- | :--- |
| **Stage 1** | **核价、物流仓配与价格指数翻绿**：rFBS/OGL-GLS 实重与抛重排雷、Ozon `-11.7%` 补贴翻绿公式、30 天自动促销底价锁、新店弹性大促中位价陷阱、东莞/福建仓 `5d → 2d` 提速 | [pricing-logistics-and-index.md](./references/pricing-logistics-and-index.md) |
| **Stage 2** | **俄语 SEO、100 分视觉图库、原生 3:4 双视频与俄语 PDF**：Yandex + Ozon 西里尔选词、安全区俄语首图规范、Rich Content `v0.3` 信任块、`8.4s + 20s` 原生 `3:4` 视频、R2 中性路径镜像 PDF 解锁 `俄语说明 = 是的` | [seo-visuals-video-and-pdf.md](./references/seo-visuals-video-and-pdf.md) |
| **Stage 3** | **价格异动排雷与竞品诊断**：区分「爬虫滞后」与「对手真亏本清仓」、规范使用 `wrong_price` vs `not_my_product` 申诉、区分俄区本土价（WB）与 Ozon 跨境卷王 | [pricing-logistics-and-index.md](./references/pricing-logistics-and-index.md) |
| **Stage 4** | **低风险广告破零与评价飞轮**：仅选「搜索」CPC（`≥2,000 ₽/品/周` + 72h 止损）、破零切 `8%–10%` 单品精选 CPO、手动单品 `mode=fast` 评价收集、自建满额折叠加防穿底 | [ads-reviews-promos-and-calendar.md](./references/ads-reviews-promos-and-calendar.md) |
| **Stage 5** | **跨境权限边界、莫斯科黄金档与免费站外引流**：识别仅限俄本土店功能（防虚假承诺）、莫斯科 UTC+3 黄金巡检与礼季日历、VK Клипы / Pinterest / Дзен / Telegram 零预算矩阵 | [ads-reviews-promos-and-calendar.md](./references/ads-reviews-promos-and-calendar.md) |
| **Stage 6** | **全后台静默自动化与实时 API 巡检**：`browser-harness` 零抢窗规范、双店 `x-o3-company-id` 防串店铁律、完整实测 JSON API 速查（漏斗加购 `hits_pdp_to_cart` / 实时指数 / 改价 / 仓库） | [silent-cdp-and-live-apis.md](./references/silent-cdp-and-live-apis.md) |

---

## 二、Lotmi 跨境运营 10 条铁律红线（实盘踩坑凝练）

1. **新店 7–14 天内严禁加入官方弹性促销**：无稳定 30 天历史价锚的新品一旦降 `-8.5%` 进官方弹性池，系统会在几分钟内把新低价重置为历史中位价、踢出活动并二次索要 `-8.5%` 穿底；必须先锁好全店 **30 天自动促销保护底价锁**（`minPriceForAutoActionsEnabled=true`），并在**到期前 5 天批量续期**。
2. **绝不盲目开启 `23%` 全店托管 CPO 与 `mode=first` 首批评价**：`23%` 托管 CPO 必吞光跨境利润；`收集首批评价 (mode=first)` 固定索要 `900 ₽ + 100% 货值` 成本极高；评价只用 **`快速收集评价 (mode=fast)` 手动新建单品活动**（严禁点页面上方自动全店模板，否则全店 SKU 自动入池！）。
3. **搜索 CPC 建单必须盯死 4 项护栏**：① 投放位只选 **`搜索`（`CAMPAIGN_PLACEMENT_TOP_PROMOTION`）**，不选 `搜索与推荐`；② 底部 **`组合模式`（关联 CPO）必须保持关闭**；③ **预算框防掩码翻倍 Bug**——选完 1 款商品后平台会自动预填 `2 000`，直接脚本写入 `2000` 会拼成 **`2 000 000 ₽`**，提交前必须读取并严格断言 `clean_budget === "2000"`；④ CPC 无自动结束日期，必须在 `TODO_CHECKLIST.md` 固化 **72 小时止损复盘节点**。
4. **首图规范（按 Ozon 现行实盘纠偏）**：**推荐在原生 `3:4`（`1200×1600 px`）第 1 张主图使用克制、高对比的俄语产品信息图（Инфографика）**，主体占比 `≥60%`，严格避开右上爱心区（`x>940, y<220`）和底边/左下促销角标区（`y>1280`）；**绝对禁止**价格/折扣/促销词、假五星、CTA、网址/二维码、中文残留（`иероглифы`）与第三方注册 IP/商标。
5. **俄语 PDF 上云路径严禁出现平台敏感词**：写入商品卡 PDF 链接（`attribute#8790`）时，URL 中任何位置出现 `lotmi` / `ozon` / `wb` 都会触发 `not_allowed_marketplace_name` 拒审；必须托管在干净中性路径（如 `https://media.example.com/guides/ru/<SKU>_guide.pdf`），等待 Ozon 后端自动镜像至 `ir-20.ozone.ru` 并合法解锁侧边栏筛选 **`俄语说明 = 是的（attribute#10996 = 82352）`**。
6. **区分「高点击不加购」的真正元凶**：有曝光、CTR `≥6%` 但 `0` 加购，优先查 3 件事——① 买家实付价是否比 Ozon 同款最低价贵 `12%–50%+`（买家点进详情页下拉看「Похожие товары 相似同款」直接流失）；② 仓库备货周期是否设了 `5 天` 导致预计送达跨过俄区节日节点（能 48h 发运的仓务必改成 **`Within 2 days`**，前端送达立刻提前 3 天）；③ 平台 `-7%` 补贴（Co-invest）是否已对新批次激活（新品刚上架前 1–2 天常处于 `0%` 补贴等待期）。
7. **绝不跟亏本清仓同行打全店价格战**：通过价格指数接口核对「买家 Ozon Card 实付价 vs Ozon 最低同款 vs WB 本土价」。对被源头厂/FBP 陆运卷穿成本线的红标款守原价陪跑、绝不投广；把调价和推广 100% 聚焦在**调降 `¥10–¥30` 即可翻绿且仍留 `≥11%` 保守净利**的款，以及**全网无同款 / 低于同款 5%–10% 的深绿王牌**。
8. **严守跨境账号权限边界，Rich Content 绝不写虚假承诺**：实测 Lotmi 跨境账号平台级屏蔽 **`Заявки на скидку`（买家砍价，`isBlocked: true`）** 与俄本土 **`Бонусы продавца`**，免费版店铺首页货架/横幅置顶配额为 `0`（需 Premium）；商品图文与 Rich Content 中**绝不能**写“支持申请折扣”等跨境不可用承诺。
9. **双店/多店物理隔离与 API 防串店铁律**：不同店铺分目录管理台账与素材；通过 `browser-harness` 调任何 API 必须显式校验并传入目标店 `x-o3-company-id` 与 `company_id`，严禁擅自改写共享 Cookie `sc_company_id`。
10. **全程后台静默与台账自动同步**：操作 `seller.lotmi-market.com` 严禁抢占前台窗口（一律 `Target.createTarget(..., background=True)` + 必要时对单 `session_id` 启用 `Emulation.setFocusEmulationEnabled`，严禁 `activateTarget`/`bringToFront`，用完关闭临时标签，不碰 `messenger`/`warehouse`）；**每次实盘改价、建仓、开广告或策略拍板后，实盘验收通过再打勾 `[x]` 并立即同步店铺 `TODO_CHECKLIST.md` 与单品 CSV 台账**。

---

## 三、高频动作 5 分钟速查

### 1. 每日漏斗与真实加购巡检（莫斯科 UTC+3，比北京慢 5 小时）
- **最佳看数节点**：北京时间 **08:30–10:00**（莫斯科前一日完整 24h 刚刚收官）、**17:00–20:00**（莫斯科午休与下午档，适合回复买家与调价）；莫斯科晚间下单主高峰为北京时间 **次日 00:00–05:00**。
- **漏斗避坑**：调 `charts/v3/table/totals` 和 `by_sku` 时，**务必同时请求 `hits_pdp_to_cart` 与 `hits_search_to_cart`**，不要只看 `to_cart`（v3 接口常只通过 `hitsPdpToCart` 返回真实商品页加购数！）。实时订单同步核查 `/api/composer-api.bx/page/json/v2?url=/app/dashboard/main` 与通知计数。

### 2. 新批次上架一次达标 `100,0 高` 清单
1. **核价与防穿底**：算清 `拿货 + 国内包材 + GLS 实重/抛重 + 14% 佣金 + 2% 电子服务 + 1% 提现 + 7% 备损`，确认叠满额折 `92` 折后仍为正利润，且同步锁 30 天 `min_auto_price`。
2. **视觉与视频**：`8` 张原生 `3:4`（`1200×1600`）黄金图库（#1 安全区俄语首图 → #2 卖点卡 → #3 尺寸比例 → #4 细节放大 → #5 对比/清单 → #6 场景礼赠 → #7–#8 实拍）+ 独立 `8.4s` 原生 `3:4` 静音视频封面（`100002`）+ `~20s` 原生 `3:4` 有声 PDP 视频（`100001`）。
3. **文字与 PDF**：西里尔规范俄语标题（禁堆砌名词防 NLP `DESCRIPTION_DECLINE`）+ 完整材质/比例属性 + `16–18` 个 `#主题标签`（总长严格 `≤250` 字符，平台硬上限 `255`）+ `v0.3` Rich Content（含 3 大信任块与 FAQ）+ 中性 R2 链接俄语 PDF 镜像至 Ozon CDN 并勾选 `俄语说明 = 是的`。

### 3. 7 天零订单诊断决策树
```text
曝光 < 50/天      → 查标题西里尔核心词、类目属性、是否错配/缺货、全店价格指数是否大面积红标
曝光 150+ 但 CTR < 4% → 重做 3:4 安全区俄语首图 + 8.4s 动态视频封面（避开爱心与底边角标遮挡）
CTR ≥ 6% 但 0 加购  → 1) 查点击是否全落在贵 15%–50% 的红标款；2) 仓备货 5d→2d；3) 挑 3–5 款厚利边缘款精准微调翻绿；4) 确认 B2 平台 -7% 补贴已激活
有加购/高点击绿标但 0 单 → 仅对 Top-1/Top-2 非强时效深绿王牌开 2,000 ₽/周「仅搜索」CPC + 手动单品 mode=fast 评价收集，设 72h 止损线，破零即转 8%–10% 单品 CPO
```
