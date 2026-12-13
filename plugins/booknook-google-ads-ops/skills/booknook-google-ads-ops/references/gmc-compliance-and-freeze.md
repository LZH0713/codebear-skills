# 书立（DIY Book Nook）账号隔离、GMC `Misrepresentation` 复审解冻（97h 实战）与冻结期纪律手册

---

## 一、开投前第 0 步：账号物理隔离与绑定清雷

1. **绝不复用有历史欠费/停用红条的旧 Ads 账号或同一卡/主体**：一旦关联极易触发 **「规避系统（Circumventing Systems）」永久封禁并连坐域名**。新独立站必须使用零交集干净主体 + 新卡 + 独立 Google 账号与干净环境。
2. **清理 GMC `Connected services` 幽灵空账号**：
   - WooCommerce 的 `Google for WooCommerce (GLA)` 或 Shopify 插件在初次向导时常自动创建一个**未认领、无绑卡、无广告系列的空 Google Ads 账号**（甚至同时生成冲突转化标签 `AW-xxx`）；
   - 这会直接拖慢甚至卡死 `Shopping ads` 审核！务必进入 GMC `Connected services` 解绑多余空账号，仅保留唯一活跃且已绑卡的 Google Ads 账号，并在站内 Pixel Manager 核对转化 ID 唯一不重复计数。
3. **完成广告客户验证（Advertiser Verification）**：虽不阻断冷启动，但通过后可解锁搜索广告**商家名称 + 品牌徽标**资产，直接拉高移动端 CTR。

---

## 二、GMC `Misrepresentation`（虚假陈述）穿透排雷与 97h 过审复盘

> **实盘取证经验**：通过安装 Clarity 录屏，甚至可以直接复现 Google 审核员（内网来源如 `gearloose.corp.google.com`）真实点击商品页、结账页、反复双击高亮比对价格的完整过程！

### 1. 触发 `Misrepresentation` 的 5 大高频死因与 100% 清雷清单

| 雷区 | 审核员实际看到的触发证据 | 一次性根治方案 |
| :--- | :--- | :--- |
| **① 多价并存 / 假划线价 / 结账自动改价** | 商详页同时出现原价、划线价、自动折扣价，结账页又自动套用 `10% OFF` 导致实付价低于 GMC Feed 价格 | **全站统一为洁净单一口价**（彻底删掉虚假划线原价与页面硬编码 `Save 21%` 角标、删掉前端隐藏折后字段、取消单件自动套券，折扣券改为手动输入且与 Feed 单价零冲突）；备份旧价后立刻推送同步 GMC 核验全部 SKU 单价一致 |
| **② 邮箱被 Cloudflare 混淆致爬虫读不到** | Cloudflare 默认开启 `Email Address Obfuscation`，审核爬虫抓源码只看到 `/cdn-cgi/l/email-protection` 而抓不到明文客服邮箱 | 在 Cloudflare 后台**关闭 `email_obfuscation`**，核验全站 HTML 源码可明文读到 `support@yourdomain.com` |
| **③ 主体透明度与物理地址残缺** | 页脚、`/contact/`、`/about/` 与 Yoast `Organization` Schema 中缺少完整公司名、街道地址或邮政编码 | 补全四处完全一致的真实主体信息、街道地址与**邮政编码**；确保客服邮箱可正常收发（配齐 SPF/DKIM/DMARC） |
| **④ 政策标准路径 404** | Google 爬虫会自动探测标准 URL `/refund-policy/`、`/return-policy/`、`/shipping-policy/`，若只在自定义合并页（如 `/shipping-returns/`）而标准路径返回 404 会减分 | 全部配置 **HTTP `301` 永久重定向**指向对应真实政策页，明确披露发货处理时效、直邮天数、30 天退换规则与 DDU/DDP 关税口径 |
| **⑤ 冲突促销 / 虚假评价 / 假快捷支付** | 遗留过期 GMC Promotions、导入虚假好评、或标榜 `Express Checkout` 实则仅加购跳转 | 永久结束冲突 GMC 促销；严禁导入假评；确保结账页 Apple Pay / Google Pay / PayPal 真实可用；主图严禁叠印促销文字角标 |

### 2. 提交复审流程与时间预期
- 确认清雷后，按指引完成 `Verify info` 身份核验再点击提审（**切忌在拒审后迁移至其他邮箱另起 GMC，必触发规避系统永久封禁！**）；
- Google 常规人工+系统复审窗口约 **`3–5` 天（实盘约 `97` 小时过审：`17/17 Approved` · `0` Limited · `0` Under review · `Needs attention` 清零）**，期间可从服务器日志观察 `Storebot-Google` 持续回访验证。

---

## 三、复审冻结期 & 过审后 48–72h 稳定期双门禁铁律

### 1. 提审冻结期（`Review requested` → `Approved`）：严守「四零纪律」
在 GMC 尚未恢复全部 `Approved` 前：
- ❌ **严禁改价**、**严禁加回划线原价**、**严禁替换已入 Feed 的商品主图**、**严禁新建 GMC 促销**、**严禁修改商家信息或重连插件**！
- ✅ **冻结期允许做的安全高价值动作**：
  1. 离线预制高对比 `1600×1600` 纯白底主图（清除 `SAMPLE TEXT` 假书与杂物背景）和 15s 无小黄车短片；
  2. 上线 SEO 长尾攻略文章（0 触碰商品价格与 GMC Feed）；
  3. **零泄漏前台扩品技巧（WooCommerce + GLA）**：若急需在独立站前台上线新一批 SKU 丰富货盘，必须在写入脚本中将全部新品锁死 **`_wc_gla_visibility = dont-sync-and-show`**，上线后立刻查数据库 **`wp_actionscheduler_actions`** 确认待处理的 `update_products` 同步队列为 **`0`**、原已入 Feed 的 SKU 零改动，实盘验证可在冻结期安全把在售 SKU 从 `17` 扩至 `32` 且 GMC Feed 零波动！

### 2. 过审后 `48–72h` 稳定观察期
- 一旦 GMC 过审解冻，`Standard Shopping` 会自动解锁起量；
- **不要在解冻当天立刻大改标题/批量换图/把几十款新品瞬间推入 Feed！** 先让现网 `Approved` SKU 稳跑 `48–72` 小时拿到真实 CPC/CTR 基线，再分批切入新图、新标题或把新品分批改为 `sync-and-show`；
- 任何单品调价（如低价测真）必须确保仍是**干净单一口价（无划线价）**，触发异步推送并去 GMC 产品详情核验新价格状态仍为 **`Approved · Show in ads`** 且 `Account issues: No issues`。

---

## 四、节庆物流截单平滑切换纪律（防退单与跳出率暴涨）

1. **提前 7–12 个工作日撤除「节前必达」承诺**：直邮时效 `7–12 business days` 时，美区圣诞前送达的真实下单截止线约在 **`12/07 – 12/12`**，到期立刻撤除全站 `Order by Dec 7` / `Arrives Before Christmas` 承诺、暂停圣诞急单搜索组、压低圣诞专属款 Shopping 出价。
2. **【实盘避坑】切常青时绝不要用“恐吓式延迟提示”吓跑访客！**
   - **血泪教训**：在商详页顶部用醒目红/黄框写 `New orders arrive after Dec 24`，Clarity 实测 `29` 个高精准付费会话平均滚动仅 `20.38%` / 停留 `25s` 就在该提示处直接跳出！
   - **正确柔化方案**：改为正向常青承接——**`New Year Cozy Delivery` + 免费可打印精美电子礼品卡（Free Printable Gift Card）**，既 100% 诚实不违规，又把“赶不上圣诞”的负面拒绝转化为“体面送礼 + 跨年宅家”的顺滑体验！
