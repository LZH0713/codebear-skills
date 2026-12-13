---
name: tiktok-shop-us-ops
description: 美区跨境 TikTok Shop（US Cross-Border Seller Center + 关联官方/渠道号）全链路冷启动、防坑上架、Shop Tab SEO 与视觉/钩子优化、V2.0 精准零寄样达人扩邀、非原创扣分申诉与0播排障、Product GMV Max 真实 ROI 护栏及后台静默巡检实战工作流：涵盖四段全成本核价、运费佣金乘数与 Hybrid V2/轻货尖刀单品包邮、考察期物流/类目受限与叠券防穿仓、移动端前38字零截断 SEO 与纯白底9图、AI搜索OFF+四项硬筛+商品卡IM达人引擎、R2无水印二创防查重素材站+Resend发信、Unoriginal Content(-8分)签章申诉与机房IP/Web挂车0播排查、Product GMV Max 合并 ROI 防虚高与海运CBT降维路径。凡用户要求"运营/诊断美国 TikTok Shop"、"TK Shop 核价/包邮/叠券排雷"、"优化 TK 商城标题/白底图/商品优化工具/商详视频"、"零寄样找美区达人/发商品卡IM/建R2素材站"、"处理 TK 非原创扣分申诉或视频0播"、"测算 GMV Max 盈亏 ROI"、"巡检 TK 流量/订单/达人/健康分"时使用。
---

# 美国跨境 TikTok Shop 全链路实战与巡检 Skill

> **适用范围**：美国跨境 TikTok Shop 卖家后台（`https://seller.us.tiktokshopglobalselling.com/?shop_region=US`）+ 关联官方/渠道 TikTok 账号（`tiktok.com` / TikTok Studio）。  
> **核心原则**：**先算清四段硬成本再定价 · 先排物流/类目/叠券雷再开售 · 先靠 38 字 SEO + 纯白底 + 0 寄样 KOC 破冷启 · 绝不盲投虚拟仓低 ROI GMV Max · 严防搬运复剪扣分与机房 IP 暗池 · 全后台零抢焦点自动化运营**。

---

## 一、全局 6 阶段执行总览（按场景直接跳转深度参考）

| 阶段 | 核心目标 | 深度参考文档 / 可复用脚本 |
| :---: | :--- | :--- |
| **Stage 1** | **四段全成本核价、考察期物流/类目排雷、防穿仓叠券与零弹窗 XML 批量上架** | [logistics-pricing-promotions.md](./references/logistics-pricing-promotions.md) |
| **Stage 2** | **Shop Tab 爆量引擎：前 38 字零截断 SEO、纯 `#FFFFFF` 黄金 9 图、商品优化清零与 0–2s 钩子重剪** | [seo-visuals-video-ctr.md](./references/seo-visuals-video-ctr.md) |
| **Stage 3** | **V2.0 精准零寄样达人引擎（`AI 搜索 OFF` + 4 项硬筛 + 深滚扫榜 + 商品卡 IM）+ R2/Resend 二创防重闭环** | [affiliate-v2-and-broll.md](./references/affiliate-v2-and-broll.md) · [creator_dedup_helper.py](./scripts/creator_dedup_helper.py) |
| **Stage 4** | **官方号隔离静默挂车发片、`Unoriginal Content (-8 分)` 签章申诉与 48h `0` 播根因排查** | [risk-appeals-gmvmax-audit.md](./references/risk-appeals-gmvmax-audit.md) · [tk_studio_post.py](./scripts/tk_studio_post.py) |
| **Stage 5** | **Product GMV Max 真实合并 ROI 护栏（虚拟仓 `4.0x–4.6x`）+ 5 档全时段智能回复与 6 看板巡检** | [risk-appeals-gmvmax-audit.md](./references/risk-appeals-gmvmax-audit.md) |
| **Stage 6** | **爆款二阶段降维扩张：常青 Top 5 海运进实体 3PL + 开通 CBT 揽收 + `$30` 全包邮 + `2.5x–2.8x` 抢份额** | [logistics-pricing-promotions.md](./references/logistics-pricing-promotions.md) · [risk-appeals-gmvmax-audit.md](./references/risk-appeals-gmvmax-audit.md) |

---

## 二、开售与运营 10 条铁律红线（踩中必亏钱、限流、扣分或封店）

1. **虚拟仓严禁开通 `由 TikTok 揽收 (CBT)`**：CBT 虽比普通 `TikTok 物流` 每单便宜 `$2.5–$3.5`，但官方卡车会在 24–48h 内上门敲美仓门取货；虚拟仓货还在国内飞必吃 **Missed Pickup（揽收扑空）** 违规封店！虚拟仓唯一合法模式是 **`TikTok 物流（投递 Drop-off）`**，仅真实海运备货进实体美仓且旺季解冻后方可开通 CBT。
2. **开售前 4 项后台排雷必检**：
   - ① `/order/free-shipping` 退出 **`三日达计划`**（虚拟仓 5–8 工作日必超时）；
   - ② 全部仓库运费模板删掉 **`Hawaii, Alaska`** 并取消勾选 **`PO Box`**（仅留本土 48 州 + DC）；
   - ③ 关掉默认满 `$15` 无条件单件包邮，核清四段全成本后改为 **`满 $78（买 2 件）全免运费`**（注意：实盘验出 `$75` 门槛在 `2×$37.99` 叠券+VIP 佣时微亏 `-$0.25`，调至 `$78` 彻底堵死；同时可精选 `3–4` 款 `2 lb` 无 `5%` 折冲突轻货单品设 `#free_shipping` 破零尖刀）；
   - ④ 去 `/challenges/missions` 领 **`新商启航激励`**（至高 `$2,980` 广告金）与平台零成本现金券。
3. **核算利润必须算清「四段硬成本」与「运费并入售价的 22.4%–32.9% 佣金税乘数」**：
   $$\text{四段硬成本} = \frac{\text{采购} + \text{国内寄货代(¥10)} + \text{虚拟仓头程(如 90/kg+9)}}{7.0} + \text{TikTok 美区尾程面单(\$7.80/\$8.65/\$9.30)}$$
   再叠加平台佣金 `6%` + 提现汇损 `1%`（按货值+买家付运费计）+ 售后预留 `5%` + 达人佣金 `10%–18%`（仅按货值计）。因达人佣金与售后仅对货值计收，**每把 `$1` 运费包进商品价，必须涨价 `$1.224–$1.329` 才保得住同等美元净利**——严禁不涨价盲目全店单件包邮！
4. **促销叠券防穿仓铁律**：商品级折扣彼此互斥取最低，但**店铺满减券 + 满额免邮 + 多买多优惠会叠加**！严禁虚拟仓期设 `Buy 2 Get 10% Off`（实盘叠券+满免+达人佣必穿仓亏 `-$0.32` 至 `-$5.72`），改用 **`Buy 2 Save $3`**（仅圈选安全 SKU 白名单）；启动 GMV Max 前必须**暂停常驻 `5%` 旗舰折**；破 `0` 评僵局严禁好评返现卡，只能用原生 **`Review Coupon $3`**（中立发券给所有 VHQ 评价）+ **`Chat Coupon $3`**。
5. **考察期类目受限与合规零容忍**：
   - 考察期跨境店通常**仅开放主营一级类目**，批量上传模板接口 `unauthorized=false` 只代表无需资质，不代表已开放经营类目（非主营类目在选择器会标 `受限 / aria-disabled`），**严禁把受限品错放到其他类目规避**；
   - 成人手工/微缩/家居装饰品锁死 **`Ages 14+`**，标题、描述、后台词、彩盒图与实拍图 **100% 剔除** `puzzle`、`dollhouse`、`toy`、`kids`、`children`、AI 幼童图、`SAMPLE TEXT` 假书道具以及一切第三方 IP 词（`Disney`/`Alice`/`Sherlock`/`Harry Potter`/`LEGO`/`Ghibli`），前置声明不含胶水与 `AAA` 电池。
6. **批量导入无草稿按钮 & 禁止 `openpyxl` 读写模板**：TikTok 官方 `.xlsx` 的 `styles.xml` 含非标 aRGB，用 `openpyxl` 重写必崩；必须用 Python `zipfile + xml.etree.ElementTree` 直接改写 `xl/worksheets/sheet1.xml`。提交导入后直接送审上架，未校完邮费与定价前务必第一时间在 `/product/manage` 全选 **`下架`** 保持 `在售 = 0`；媒体中心图片每批 `≤64` 张上传提取官方 CDN 链接，商详 PDP 视频通过 `DOM.setFileInputFiles` 传合规 `SAR 1:1`（`720×1280`）成片或借官号自动导入 0 弹窗挂载。
7. **防站外导流违规（零外链铁律）**：挂小黄车视频的画面、口播、字幕、简介以及 **TikTok 站内达人聊天框（`/affiliate/im`）中绝对禁止出现任何外部独立站域名、网盘链接或 `Link in bio`**！给达人发无水印 B-Roll 一律站内索取邮箱，再经自建 Cloudflare R2 边缘素材页 + **Resend API** 发邮件送达。
8. **严禁跨号原样复发视频 / 严禁直接投喂无二创工厂复剪片（防 `Unoriginal Content -8 分`）**：
   - 同一工厂素材或旧官方号已发视频，在新绑定官方号原样/微剪重发会在几分钟内触发 **`Creator Monetization: Unoriginal Content (-8 分)`**（下架挂车+暂停佣金提现）；
   - 给达人分发无水印 B-Roll 时，必须在素材页与邮件顶部显式提示 **二创防查重规范**（加口播/画中画/绿幕/变速裁剪或静态图文轮播），严禁直接原片搬运！一旦误判，立刻走「法人签章授权函 + 绑定截图 + 剪辑工程图 + `≤500` 字事实申诉」10 小时内摘帽恢复 `200/1000`。
9. **虚拟仓 Product GMV Max 严禁盲设 `2.2x–3.2x`**：GMV Max 面板分子包含买家付运费（导致面板 ROI 虚高 `12%–21%`），且默认混入自然单并忽略达人佣金双吃！虚拟仓期必须**仅投白名单高毛利 SKU + 停 `5%` 折 + 强制开启 `Affiliate Cost Optimization` + 锁定合并面板 ROI `4.0x–4.6x`**（止损 `3.4x`）；只有海运入美仓 + 开通 CBT 降本 `¥82–¥150/单` 后，才可下探至 `2.5x–2.8x` 激进抢份额。
10. **自动化零抢窗口 & 反爬红线**：所有 `browser-harness` 后台任务与巡检脚本一律使用 `Target.createTarget(..., background=True)` + `Target.attachToTarget(flatten=True)` + `Emulation.setFocusEmulationEnabled(True)` + 3 层弹窗拦截，**绝不抢占用户 Chrome 前台窗口**，任务结束仅关闭新建临时标签页；遇到任何滑块/安全验证立刻停止交由人工处理。

---

## 三、核心实战工作流速查

### 1. 冷启破冰必做：Shop Tab 曝光暴涨 50× 组合拳（实盘验证 `115/7d → 5,727/7d`）
1. **移动端前 `35–38` 字符零截断 SEO**：按 `[高意图主题/受众] + [核心品类大词] + [第一视觉/机关/LED]` 重写全店标题（词边界落在 `≤38c`，总长 `128–134c` Good Tier），实盘曾修复 `12/17` 款漏大词、`0/17` 前 38 字露 LED/机关的隐身缺陷，单日曝光直接飙升至 `2,657`（`+142.87%`）！
2. **全店 `#FFFFFF` 纯白底亮灯首图（`1600×1600`，主体占比 `82%–86%`）+ 黄金 9 图**：彻底清零 `SAMPLE TEXT` 假书、AI 幼童图、重复角度图；进 `/product/optimizer` 把待优化商品清零（单删一张过暗杂图即可把 `低质` 秒翻 `优质`；**拒绝**会把核心卖点词推到句尾的 AI 标题建议）。
3. **2 lb 轻货单品 `$0` 门槛默认包邮破零尖刀**：在虚拟仓全店满 `$78` 免邮的基础上，挑选 `3–4` 款无 `5%` 折冲突的 `2 lb` 轻货核算包邮安全价并打开单品 `#free_shipping`，同时补齐主推 SKU 商详 PDP 视频。

### 2. V2.0 精准零寄样达人引擎（实盘进橱窗率暴涨 10×+）
> **惨痛复盘**：早期用 `AI 搜索` + 泛词每波拉 `50` 人不附商品卡，混入大量 `$33K–$196K` 女装/美妆/折扣商业大号，前 7 波 `350` 人仅 `2` 人进橱窗（`0.57%`）、`0` 回复！升级 V2.0 后，Wave 8 首战 20 分钟即获 2 位垂类 KOC 热情回复，总进橱窗达人迅速从 `2` 人跃升至 `20` 人（`0` 寄样成本）。

1. **硬锁 4 项精准筛选**：关闭 `AI 搜索`（`AI 搜索 = OFF`）→ 锁定垂类精细子类目（如 10 个 DIY/家居/图书/收藏子类目）+ 粉丝 `1K–50K` + 30d GMV 仅勾 `$0–$5k` & `$5k–$25K` + 排序交替使用 `相关性` 与 `互动率`；
2. **深滚扫榜 + 严选 `20–30` 人/波**：不要只抓首屏 12 行！通过滚动列表容器 `.scrollContainer` 深度翻页扫描 `150–600` 候选，结合 [creator_dedup_helper.py](./scripts/creator_dedup_helper.py) 全量去重，一票否决女装/美妆/宠物/折扣号，**宁缺毋滥，绝不凑泛号**；
3. **显式关闭默认免样品 + 双步防错位 IM 商品卡破冰**：创建定向计划（名称 `≤30c`，`18%/16%` 高佣，**显式核验关闭 `提供免费样品 = OFF`**，正文零外链）→ 从计划详情页初始化全员会话 → 进 `/affiliate/im` 逐一核对聊天窗口顶部 `@handle`（防切换延迟错位）→ 通过右侧 `商品` 栏发出 **`1` 张高佣可点商品卡 + `2` 句零外链轻破冰**（`0` 额度消耗）；
4. **双黄金档扩邀 + 5 档智能回复托管**：北京时间 `08:15`（美东晚 `19:15`）& `22:15`（美东早 `09:15`）定时扩邀；`01:25 / 09:25 / 11:25 / 13:25 / 23:25` 五档自动执行 **Case A–F 智能回复**（留邮箱自动调 Resend 发出带二创提示的 R2 素材站、新进橱窗即刻补发 `0` 额度致谢激活）。

### 3. 官方号挂车发片、0 播诊断与每日 6 看板巡检
- **发片与美区闸门**：调用 [tk_studio_post.py](./scripts/tk_studio_post.py) 前强制校验出口 IP 为 `US`、时区 `America/Los_Angeles`、文案清空归 `0/4000` 不泄文件名、小黄车展示名改写 `≤29` 字符完整短名。
- **48h 全 `0` 播排障决策**：若官方号健康分 `200/1000` 零违规、视频均为 `US / isECVideo: 1` 但满 `48h` 仍全 `0` 播，**立刻停用 Web+直挂车批量投喂**，切出 `10s` 纯新零文字无小黄车原片，用**真实手机 App 刷同垂类 10–15 分钟后发纯自然试流片**：`2–6h` 破 `100+` 播说明是 Web+直挂车压流；若 `24h` 仍 `0` 播则实锤账号暗池或机房段 IP 风控，直接转向**美区垂类达人矩阵为主**或换纯净美区住宅 IP 重启。
- **每日 6 看板巡检**：① 数据罗盘流量与渠道拆分 → ② 订单与 24h 履约/考察期限单 → ③ 官方号/达人视频播放与留存流失秒数 → ④ 达人 IM 未读清零（Case A–F）+ 新进橱窗激活 + 剩余额度 → ⑤ 买家客服 `<24h` SLA + 店铺/达人健康分 `200/1000` → ⑥ 输出 1–3 条最高杠杆行动建议。
