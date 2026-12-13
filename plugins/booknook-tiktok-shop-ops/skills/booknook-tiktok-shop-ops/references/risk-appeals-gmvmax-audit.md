# 书立（DIY Book Nook）美区 TK Shop 风控申诉、0 播排障、Product GMV Max 真实 ROI 与全后台巡检手册

---

## 一、`Unoriginal Content (-8 分)` 实战避雷与 100% 胜诉申诉 SOP

### 1. 触发根因（真实踩坑记录）
- **高危雷区 1（跨官方号复发）**：新绑定官方号直接发布旧官方号已发过的同款复剪片，即便出口 IP 为 `US`、画面做了微剪，仍会在发布约 **`4 分钟` 内**触发 **`Creator Monetization: Unoriginal Content（-8 分 · 下架全部视频挂车、降低曝光、佣金提现冻结 60 天）`**！
  - 注：此处罚扣的是**达人侧健康分**（`/creator?shop_region=US&tab=policy`：`200 → 192`），通常不连坐店铺健康分（`/health-center` 仍 `200/1000`），但累计达 `12/24` 分会直接封禁挂车权限！
  - **止损红线**：一旦触发，**立即 HARD STOP 停掉所有复剪片自动发片队列**，旧号已发过的原片绝不再原样重发。
- **高危雷区 2（达人原片直发或混用旧片）**：第三方达人若未做二创或把品牌 B-Roll 与自己发过的旧视频混剪，同样会吃 `-8` 分且平台自动申诉通过率极低。

### 2. 官方账号误判 `-8` 分必胜申诉包（实盘 `<10` 小时获批 · `192 → 200/1000` 满血恢复）
TikTok Seller Center 网页端 `/creator?shop_region=US&tab=policy` 可直接点击「申诉」（限 **`500` 字符** + 最多 **`10` 张 `JPG/PNG ≤ 5MB`**）：
1. **核心证据 5 件套**：
   - ① **法人手签 + 公司公章《官方账号品牌素材授权书》**（英文主体、明确列出店铺编码 `<STORE_CODE>`、主体名称、旧官方号 UID/绑定日期、新官方号 UID/绑定日期、涉事视频 ID 与原视频 ID、明确声明属同店官方号迁移非搬运）；
   - ② **Seller Center 官方账号绑定历史截图**（证明新旧两个 TikTok 号均绑定在同一家店铺名下）；
   - ③ **本地原始剪辑工程/时间轴/源素材目录截图**（证明视频由商家自有素材内部剪辑生产）；
   - ④ **商品后台 SKU 列表截图**（对应涉事商品 ID）；
2. **`≤500` 字符高密度英文申诉词模板（实盘通过范本）**：
   > `Same-store official account migration by <LEGAL_ENTITY_EN> (<BRAND> US Shop <STORE_CODE>), NOT copying. @<OLD_HANDLE> (UID <OLD_UID>, bound <DATE>) & @<NEW_HANDLE> (UID <NEW_UID>, bound <DATE>) belong to our shop. Video <NEW_VIDEO_ID> promotes our SKU <PRODUCT_ID>, migrated from former Video <OLD_VIDEO_ID>. Attached: signed authorization letter, binding proofs & project files. Restore 8 pts.`
3. **第三方达人申诉协助边界**：若合作达人因用我方 B-Roll 被判扣分，第一时间提供「法人签章达人品牌授权函（JPG+PDF）+ `≤500` 字申诉词」经 Resend 发其邮箱并在站内 IM 零外链安抚；同时坦诚提示：若其混用了本人旧视频，自动复审极易驳回，建议改用实拍或高清静图轮播规避。

---

## 二、官方号 `48h` 全 `0` 播根因排查矩阵（区分 Web 压流 vs 机房 IP 暗池）

即使账号健康分恢复 `200/1000` 零违规，且通过 `curl` 核验视频均为 `statusCode: 0`、`locationCreated: "US"`、`isECVideo: 1`，仍可能出现连续 `3` 条新片满 `48h+` 全部 `playCount: 0`！切勿盲目继续硬发，按以下 **2 步诊断试验** 精准定性：

1. **前置检查（隔离问题）**：
   - 检查发片出口 IP 所属 ASN：**VPS/数据中心机房 IP 段**叠加 **网页版 TikTok Studio 后台上传 + 新号直接挂小黄车**，是美区 `0` 播静默限流（Shadowpool）头号诱因。
2. **执行「真机纯自然破 0 试流测试」**：
   - 从从未发过 TikTok 的全新实拍原片中切出 **`10` 秒 `1080×1920` `30fps` 零文字/零贴纸/零小黄车**纯净素材，通过私有临时直链传至真机；
   - 在美区真机 App 上先自然刷目标垂类标签（如 `#booknook`）`10–15` 分钟建立活跃行为信号，再用 App 原生加流行音乐/短文案发布（**绝对不挂小黄车**）；
   - **二分判定**：
     - **发后 `2–6h` 破 `100+` 播** → 证实账号健康，此前 `0` 播系「Web 上传 + 直接挂车」触发风控；后续转为真机原生发片或先发纯自然再测试挂车；
     - **发后 `24h` 仍 `0` 播** → 实锤该账号已进暗池或所用机房 IP 段被拉黑；**立即止损，不再在官号死磕**，将内容放量主战场切换为 **美区本土垂类达人矩阵**，或彻底更换**纯净美区住宅 IP + 真机新号**重启！

---

## 三、Product GMV Max 真实 ROI 核算陷阱与三阶段放量纪律

美区已全面下线传统 VSA/PSA，**Product GMV Max** 是唯一官方放量广告引擎。但直接套用经验值设 `Target ROI 2.5x–3.0x` 会让虚拟仓卖家惨亏！必须先看清 **3 大核算陷阱**：

### 1. 三大 ROI 幻觉（实算揭露）
1. **分子含买家付运费（面板 ROI 虚高 `12%–21%`）**：GMV Max 面板 `Total Gross Revenue` 计入买家支付的 `$7.80–$9.30` 运费，但毛利只来自货值！若把纯货值盈亏线 `3.05x` 当作面板 ROI 填进后台，每出一单直接亏钱。
2. **全渠道混合归因（自然单倒贴广告幻觉）**：开启 GMV Max 后，在投商品的全部自然商城单+达人单都会算进分子！设自然与达人底盘占比为 $\alpha$，真实付费增量 ROAS 为 $(1 - \alpha) \times \text{Dashboard ROI}$。
3. **达人佣金“双吃”（Double Dipping）**：默认 GMV Max 只算 `GMV ÷ Ad Spend`，完全忽略 `12%–18%` 达人佣金！
   - **必开救命开关**：强制打开 **`Affiliate Cost Optimization`（达人成本优化）**，改为按合并公式出价：
     $$\text{ROI}_{\text{Ad+Aff}} = \frac{\text{Total Gross Revenue}}{\text{Ad Spend} + \text{Affiliate Cost}}$$
   - 开启后，无论成交来自自营素材还是达人素材，合并盈亏线统一锁定等于「0% 达人自营面板盈亏 ROI」！

### 2. 虚拟仓 vs 海运+CBT 投放红线对比（5,000 次仿真铁证）

| 维度 | **Stage 1：新商广告金试水** | **Stage 2：虚拟仓 GMV Max** | **Stage 3：海运实体 3PL + CBT** |
| :--- | :--- | :--- | :--- |
| **启动门禁** | 仅用平台返还广告金（`$10/$200`），**0 评前禁烧自有现金** | 目标 SKU 累计 **`≥3–5` 条真实带图好评（`≥4.5★`）** + 单品素材池 `≥8–12` 条（自然播 `≥300`、2s 留存 `≥35%`、完播 `≥8%` 或车 CTR `≥3%`） | 单品虚拟仓月销稳破 `30–50` 单 → Top 5 海运入实体美仓 + 开通 **CBT 揽收** + 全店 `$30` 单件全包邮 |
| **选品与促销前提** | 仅白名单 Top 3 厚利旗舰 | **仅投白名单高毛利 SKU（绝不全店乱选）**；投放前**必须暂停常驻 `5%` 旗舰折** | 覆盖海运 Top 5 常青爆款（含海运直降 `¥150` 的原禁投重货逆袭款） |
| **合并 Target ROI** | `4.0x–4.5x`（测卡为主） | **锁死 `4.0x–4.6x`（基准 `4.55x`，止损 `3.4x`）**<br>⚠️ 盲设 `2.2x/2.8x` 每投 `$1,000` 直亏 `$376–$510`！ | **大胆下探至 `2.5x–2.8x`**（此时盈亏线已跌至 `~2.0x–2.2x`，稳留 `10%–14%` 净利激进抢份额！） |
| **日预算与学习期** | `$20–$30/天` | `$30–$50/天` 起步 → 达标每次加 `25%–30%`，封顶 `$150/天`；**改参数后锁 72h 绝不乱动** | 放开至 `$200–$500/天`，备妥 `50+` 达人/自营混合素材池 |

### 3. Spark Ads「投流换降佣」防双吃谈判 & 4 条硬止损
- **Spark 授权入池标准**：仅对达人自然挂车视频满足 `自然播 ≥ 1,000` + `GPM ≥ $25` + `自然出单 ≥ 2 单` 索取 `30–60` 天 Spark Code；
- **投流换降佣**：承诺对达人爆片投入 `$200+` 广告费帮其涨粉并放大 5–10 倍出单量，同时建专属定向计划将其佣金从 `18%` 阶梯降至 **`12%`**，瞬间释放 `$3.5–$4.5/单` 广告利润垫，达成双赢；
- **4 条硬止损线**：① 单条素材消耗 `≥ 1.5× 客单价` 且 `0` 单 → 立即剔除；② 满 72h 学习期合并 ROI `< 3.4x` 且连跌 2 天 → 上调 ROI 或暂停；③ 每 14 天按已结算净营收复核（扣退款后净利 `<3%` 缩预算 `40%`）；④ 虚拟仓 **`T+18` 天回款账期**（空运 6–8 天 + 结算 10–12 天），放量前必须预留充足流动周转金防账面盈利但现金流断链！

---

## 四、`browser-harness` 后台零抢窗口发片规范 & 每日 6 看板巡检

### 1. 纯后台隔离工程铁律（与 Google Ads / 其他任务并行零冲突）
1. **绝不调用 `switch_tab(..., activate=True)` 或 `Page.bringToFront`**：新建临时标签页必须传 `Target.createTarget(url=..., background=True)`，接管用 `sid = cdp("Target.attachToTarget", targetId=tid, flatten=True)["sessionId"]`，所有 CDP 指令显式传 `session_id=sid`，结束在 `finally` 仅关闭新建的临时标签页；
2. **注入 3 层防弹前台拦截**：点击可能触发新窗口的按钮前，先 Hook `window.open` 与 `<a target="_blank">` 捕获 URL 再后台打开；
3. **隐藏页富文本/视频解码解锁**：对 `sid` 开启 **`Emulation.setFocusEmulationEnabled(enabled=True)`**（必要时配合 `Page.setWebLifecycleState(state="active")`），否则 TikTok Studio DraftJS 编辑器会拒绝 `selectAll` 把原文件名当文案发出去！
4. **发片强制 4 项闸门**（已封装于 [tk_studio_post.py](../scripts/tk_studio_post.py)）：
   - 美区出口 IP 与 `America/Los_Angeles` 时区预检通过；
   - DraftJS 文案清空强断言 **`0/4000`**，输入后校验不含文件名；
   - 小黄车展示名通过原生 setter 改为 **`≤29` 字符完整卖点短名**（绝不留默认 30 字残词）；
   - 双自检（版权/内容）均为 `No issues found`，发完后尽量用 `curl` 查 `locationCreated` / `isECVideo` 不另开标签页。

### 2. 每日 6 看板巡检清单（`01:25 / 09:25 / 11:25 / 13:25 / 23:25` 五档托管）
1. **数据罗盘**（`/compass/data-overview`、`/compass/product-traffic-analysis`、`/compass/product-analysis`）：今日 + 近 7 天 GMV、订单、曝光、点击、CTR、CVR 及 **商城 / 商家视频 / 达人视频 / 直播** 渠道拆分 + Top 5 曝光单品；
2. **订单与履约**（`/order`、`/order/return`）：待发货、24h 即将超时预警、考察期日限单进度（`x/50`）、按收货州就近选美东/美西仓走预上网面单；
3. **视频实时表现**（`/tiktokstudio/content` & `/tiktokstudio/analytics/<video_id>`）：公开状态、实时播放、均停、完播率、流失秒数与评论区买家提问回复；
4. **达人漏斗与 IM 清零**（`/affiliate/im` + `/affiliate/collaboration/target-invitation` + `/affiliate/collaboration/open-collaboration`）：未读清零（Case A–F）+ Resend 自动发素材 + 新进橱窗 `0` 额度激活 + 剩余额度；
5. **买家客服与双健康分**（`/chat/inbox/current` + `/health-center` + `/creator?tab=policy`）：未读买家 `<24h` SLA `100%`、店铺分 `200/1000`（或 `SPS ≥ 4.4`）、达人分 `200/1000` 零新增违规；
6. **输出 1–3 条当下最高杠杆行动建议**并同步回写运营台账（先实盘验收再打勾 `[x]`）。
