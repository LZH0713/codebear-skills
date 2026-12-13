# 书立（DIY Book Nook）V2.0 精准零寄样达人引擎、商品卡 IM 防错位与 R2+Resend 二创闭环手册

> **实盘跃迁对比**：  
> - **V1 粗放模式（前 7 波 350 人）**：开 `AI 搜索` + 泛词 + 不锁粉丝/GMV + IM 不附商品卡 → 混入大量 `$33K–$196K` 女装/美妆/折扣商业大号，仅 **`2/350`（`0.57%`）进橱窗、`0` 回复**。  
> - **V2.0 精准模式（Wave 8+）**：关闭 `AI 搜索` + 4 项硬筛 + 深滚扫榜 + 严选 `20–30` 垂类 KOC + IM 发高佣可点商品卡 → **首战 20 分钟即获 2 位垂类达人热情回复，单波进橱窗率跃升至 `20%`（`6/30`），全店总进橱窗迅速突破 `20` 人，全程 `$0` 寄样成本！**

---

## 一、为什么高客单/重货/拼装类目必须走「0 寄样优先」？

虚拟仓单件样品直邮成本高达 `$30–$46`，且寄送 `7` 天 + 拼装 `3–5` 小时 + 剪辑排期动辄 `15–20` 天，冷启动盲寄 `30` 份样品极易被羊毛党白嫖拖垮现金流。应建立 **「三通道零寄样漏斗」**：

| 通道 | 目标人群 | 样品策略 | 佣金配置 | 核心打法 |
| :--- | :--- | :---: | :---: | :--- |
| **通道 A：V2.0 精准垂类定向 + 商品卡 IM** | `1K–50K` 粉、30d GMV `$0–$25K`（重点 `≤$12K`）的手工/微缩/书虫/桌搭真实垂类 KOC | **100% 0 寄样**（显式关 `提供免费样品`） | 旗舰 **`18%`** · 引流 **`16%`** | **最高转化通道**：已有同源/竞品成品的可直接 15s 书架合集换链，无实物可发 R2 4K 无水印二创素材包 |
| **通道 B：公开联盟广撒网** | 选品广场好物混剪、图文轮播、绿幕推荐达人 | **`免费样品 = OFF`** | 主力 **`15%`** · 常规 **`12%`** · 重货 **`10%`** | 全店常驻开启 `自动新增商品`，出单才分佣零风险 |
| **通道 C：买样出单返现 + 后期精寄** | 主动私信索要免费样品、但未达头部门槛的垂类博主 | 领券自购 + **出满 3 单 100% 退样费** | **`18%`** | 100% 过滤羊毛党，且不少达人接受后直接先加多款进橱窗；等出单验证后再向 `CFR ≥ 85%` & `GMV ≥ $2K` 头部精寄 `5–8` 份 |

---

## 二、V2.0 精准垂类零寄样扩邀 SOP（纯后台 `browser-harness` 执行）

### 1. 达人筛选 4 项硬锁 + 深滚扫榜（绝不凑泛号！）
1. 进入 `/affiliate/creator`（寻找达人），**首先关闭 `AI 搜索`（`AI 搜索 = OFF`）**——开启 AI 搜索会绕过类目过滤把海量女装/美妆/大牌折扣号塞进结果页！
2. **硬锁 4 项筛选控件**：
   - **商品类目**：仅勾选与产品强相关的精细子类目（如玩具和爱好 / 手工 DIY / 家居装饰 / 图书 / 收藏品，按品类精确限定）；
   - **粉丝数**：**`1K – 50K`**（腰尾部真实垂直 KOC，回复率与免费加橱窗意愿远高于大号）；
   - **30 天 GMV**：仅勾 **`$0–$5k`** + **`$5k–$25K`**（人工复核时优先 `GMV > $0` 且 `≤ $12K` 活跃带货小号，避开 `$30K+` 只接坑位费的机构号）；
   - **排序轮换**：每波交替用 **`相关性`** 与 **`互动率`** 扫描竞品/垂类精准词根（如 `Cutebee`、`Rolife`、`Robotime`、`Tonecheer`、`MiniCity`、`DIY book nook`、`miniature`、`3D wooden`、`bookish`、`craft hobby`）。
3. **突破首屏 12 行局限（深滚扫榜）**：达人列表为虚拟滚动容器（如 `.scrollContainer-*`），脚本必须驱动容器向下滚动采集 **`150–600` 位候选**，结合 [creator_dedup_helper.py](../scripts/creator_dedup_helper.py) 全量去重历史已邀名单。
4. **人工/规则一票否决黑名单**：看到女装、美妆护肤、保健品、宠物食品、日百折扣大号（deals/coupons）一律剔除；每波精选 **`20–30` 位**高纯度垂类 KOC，**宁缺毋滥，严禁为凑满 50 人塞入泛号浪费新手触达额度**！

### 2. 定向计划创建 + 显式关免样
- 计划名称严格 **`≤ 30` 字符**（如 `Brand VIP 18% Wave 15`）；
- 圈选 `10` 款高佣主推 SKU（旗舰 `18%` / 引流 `16%`，超重低利款绝不进 `18%` 池）；
- **强校验开关**：显式检查并关闭默认勾选的 **`提供免费样品 = OFF`**（确认显示 `仅佣金`）；
- 联系方式仅填官方 Email 字段，**邀请正文 100% 零网址、零 `.com` 外部链接**。

### 3. 双步防错位「商品卡 + 2 句轻破冰」IM 流程（0 额度消耗！）
> **核心坑点**：直接循环点左侧达人列表立刻发消息，前端异步切换延迟会导致把 `@A` 的称呼错发到 `@B` 窗口！
1. **第一步（初始化会话）**：创建计划提交后通过接口监听或列表页拿到新 `Plan ID`，打开定向计划详情页对本波 `20–30` 位达人逐一触发 `聊天 / 发消息` 完成会话初始化（**对已定向邀请的达人发直聊 IM 消耗额度为 `0`！**）；
2. **第二步（防错位核对 + 商品卡轰炸）**：进入 `/affiliate/im`，每次点击会话后**强制读取并断言聊天窗口顶部显示的 `@handle` 与目标完全一致** → 点击右侧 **`商品`（Products）** Tab 搜索主推高佣单品（如单笔赚 `$9.54 · 18%` 的核心旗舰）→ 悬停点击 **`发送`** 并验证消息流已渲染可点商品卡片（如 `.productCard-*`）→ 紧跟发出 **`2` 句极简零外链轻破冰**！
3. **回写台账**：调用 [creator_dedup_helper.py](../scripts/creator_dedup_helper.py) 将本波 `Wave N`、`Plan ID`、`handles`、`im-handles` 与 `remaining-quota` 增量写入去重台账。

---

## 三、双黄金档扩邀 + 5 档全时段智能回复自动化架构

### 1. 美区达人在线双黄金档（冬令时换算 GMT+8；夏令时整体提前 1 小时）
- **第一黄金档（全天最强）**：北京时间 **`08:15`**（美东前晚 `19:15` / 美西 `16:15`）— 东西岸全员在线选品加橱窗、清收件箱；
- **第二黄金档（早间开工档）**：北京时间 **`22:15`**（美东早 `09:15` / 美西 `06:15`）— 全职 UGC 达人敲定当日拍摄清单；
- **避开死区**：北京时间 `14:00–20:30`（美区深夜），此时发 IM 易被同行信息压底。

### 2. 5 档智能回复巡检（`01:25 / 09:25 / 11:25 / 13:25 / 23:25`）与 Case A–F 决策树

| 场景类别 | 触发信号 | 自动化执行动作（严格零外链） |
| :---: | :--- | :--- |
| **Case A** | 达人已留下邮箱索要素材 | **严禁站内发链接！** 立刻调 Resend 脚本将 R2 无水印素材页发至达人邮箱（自动防重记账），再在站内回“已发邮箱请查收并提示二创防查重” |
| **Case B** | 达人回复感兴趣 / 要素材但未留邮箱 | 站内秒回引导直接打出邮箱（`just write out your email here`）并顺手问最喜欢哪款主题 |
| **Case C** | 达人索要免费样品 | 站内秒回**双轨零白嫖话术**：轨道 1 零等待发 4K 无水印 B-Roll + 静图轮播立拿 `18%`；轨道 2 领券自购 + 出满 `3` 单全额退样费 |
| **Case D** | 检测到新进橱窗达人（定向或公开联盟） | 立刻发 **`0` 额度致谢激活 IM**，确认 `18%` VIP 佣金已生效并邀请留邮箱领 4K 素材/脚本；随后按 `D+0` 发素材 / `D+3` 发脚本 / `D+7` 承诺爆片 Spark 投流扶持跟进 |
| **Case E** | 常规咨询（价格/运费/尺寸/是否含胶水电池） | 按店铺实时事实秒回（不含胶水与 AAA 电池、满 `$78` 免邮或指定单品包邮），零外链 |
| **Case F** | 付费坑位费 / 复杂定制议价 / 平台扣分求助 | 先暖回安抚、**绝不擅自承诺付费坑位**，立刻标红上报商家决策（若遇素材误判扣分，按风控手册走授权函协助流程） |

---

## 四、即用合规英文话术模板（零外链 · 防站外导流）

1. **V2.0 商品卡后 2 句轻破冰**（紧接高佣可点商品卡发出）：
   > `Hi @handle! Love your cozy craft & bookshelf vibe — I just unlocked 18% VIP commission ($8–$12/sale) on this kit for you, no sample wait needed! Reply with your email anytime if you'd like our 4K unwatermarked B-roll clips & HD photos (for voiceover/green-screen/carousel posts) to test it fast!`
2. **新进橱窗 0 额度致谢激活（Case D）**：
   > `Thank you so much for adding our kit to your Showcase! Your 18% VIP commission is live — if you'd like our clean 4K unwatermarked raw B-roll clips & HD lit photos so you can post quickly without waiting on shipping, just drop your preferred email right here anytime!`
3. **索要免费样品双轨转化（Case C）**：
   > `Hi! Because each solid wooden kit weighs 2–3 lbs with air shipping, we offer two fast paths: 1) Zero wait: reply with your email and I'll send our 4K unwatermarked B-roll & HD photo pack today for Voiceover, Green Screen, or Photo Carousel posts at 18% VIP commission! 2) Hands-on build: grab your favorite kit with our store coupon + 18% VIP link, and once your video hits 3 orders, message us your order ID for a 100% sample reimbursement!`
4. **Resend 发信完成后的站内确认（Case A）**：
   > `Got your email — thank you so much! Just sent our 4K unwatermarked B-roll & HD photo hub to your inbox (please check spam/promotions just in case). Quick tip: adding your own voiceover, green screen, or photo carousel edits helps TikTok score it 100% original. Your 18% VIP link is live whenever you're ready!`

---

## 五、Cloudflare R2 V2.0 模块化素材站 + 防查重二创规范 + Resend 闭环

1. **为什么自建 Cloudflare R2 自定义域名页吊打 Google Drive / Dropbox**：
   - 免登录、无病毒扫描阻断或下载配额超限、`$0` 出口流量费、美西 CDN 秒开，iPhone Safari 原生内嵌播放 `<video controls playsinline>` 并一键下载单款/全量 ZIP。
   - 若用 URL Rewrite 将 `/creators` 指向 `/creators/index.html`，务必在 `<head>` 加 **`<base href="/creators/">`** 防无斜杠访问断链，并加 `<meta name="robots" content="noindex, nofollow">` 防搜索引擎收录。
   - 上传优先用 Cloudflare API 签发 30 分钟前缀隔离 STS 临时凭证，不落长期密钥。
2. **V2.0 模块化素材结构（显著提升达人二创率与过审率）**：
   - 不要只扔一条成品长视频！拆成：**① `3s` 强视觉钩子短片段** + **② 净画面无字 B-Roll** + **③ `-14 LUFS` 纯净 ASMR 音轨** + **④ 透明绿幕 PNG** + **⑤ 高清实拍图（适合零风险图文轮播 Photo Carousel）**。
3. **【血泪必加】顶部高亮 `Originality & Anti-Dedup Guide`（防达人吃 `-8` 分）**：
   - **实盘教训**：有活跃达人拿我方原片混剪本人旧视频直接发布，触发 TikTok `taking footage without permission / Unoriginal Content (-8 分)` 且自动审核驳回申诉！
   - 必须在 R2 网页顶部与 Resend 邮件正文中醒目提示达人：**① 严禁直接无修改上传原片或混入本人已发过的旧视频；② 务必叠加个人口播/绿幕出镜/画中画/变速裁剪/重新配乐，或改用高清静图做 TikTok 图文轮播（Photo Carousel）避开视频指纹查重**！
4. **Resend 发信安全架构**：
   - `RESEND_API_KEY` 仅存远程安全服务器（`chmod 600`），通过已验证 SPF/DKIM/DMARC 的品牌邮箱（`support@yourdomain.com`）发信，并维护本地 CSV 去重日志，邮件里同步最新运费口径（如满 `$78` 免邮 + 指定单品包邮）。
