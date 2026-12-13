# 02 · LED 镜子独立站：混合建站架构、LCP/WebP 提速、移动 CRO 与评价合规

> 专属场景：美区 LED 化妆镜 WP/WooCommerce + 静态前台混合站从 `v1` 迭代至 `v26`、结合 PageSpeed / Lighthouse / Microsoft Clarity 逐帧录屏诊断的全量实盘经验。

---

## 一、混合架构选型与 Docker / WP-CLI 运维坑

### 1. 先锁死单国单币种，再选技术栈
- 纯美区（EN / USD）起步可省去多语言/多币种/欧洲本地支付插件（年省 `¥2,000+` 且大幅减少脚本膨胀与兼容性冲突）。
- **静态前台 + WordPress/WooCommerce 结账与博客**混合架构优势：商详页/分类页纯静态 TTFB `~0.2s`，结账与博客复用 Woo 成熟生态；核心难点是 **WP 页面与静态站头部/页脚/购物车抽屉的一致性**。

### 2. 部署与脚本化高频踩坑
- **WooCommerce 11.x 默认开启 `Coming Soon`**：站主登录态看不出，隐身模式打开 `/shop/` 却是空占位页。上线第一件事校验 `woocommerce_coming_soon = no` 并隐身验收。
- **容器仅绑定 `127.0.0.1:<port>`**：防绕过宿主机 Nginx 与 Cloudflare 直连源站 IP。
- **`wordpress:cli` 默认 128M 内存必 OOM**：加载 WooCommerce（ActionScheduler）直接致命报错，且环境变量 `PHP_MEMORY_LIMIT` 对 CLI 无效。固定写法：
  ```bash
  docker-compose run -T --rm --entrypoint php wpcli -d memory_limit=512M /usr/local/bin/wp ...
  ```
- **SSH + Docker 四坑**：
  1. `docker-compose run` 加 `-T` 和 `</dev/null` 防止吞掉外层脚本 stdin；
  2. `ssh host 'docker-compose ... > /path'` 重定向落在**宿主机**而非容器内 → 改用 `docker cp`；
  3. 双引号 SSH 内嵌 `php -r` 会吃掉 `$wpdb` 变量，静默返回假 `0` → **一律本地写 `.php` → `scp` → `docker cp` → `docker exec php` → 独立脚本回读验真**；
  4. `wp option update x - --format=json` 在 SSH+compose 下常报 `Invalid JSON: -` → 用 `wp eval` 配合 `base64_decode` 写入。
- **混合站 Chrome 注入两坑**：
  - 拼接路径时避免 `root + img` 重复前缀产生协议相对路径 `//images/...`（浏览器解析为 `https://images/...` 导致全站 `/cart/` `/blog/` 断图）；
  - Botiga 等主题在 `≤1024px` 会隐藏 `.site-header`（切自家移动端头部），导致注入静态头部在手机端消失——必须加限定作用域的 `@media` `display: block !important`，并做手机宽度实机验收；
  - 深色页脚内 WordPress 标题易继承黑色字体导致不可见，显式写死 `.site-footer.on-dark h2, h3 { color: #FAF7F2 !important; }`；博客宽表格在 `≤900px` 必须 `display: block; overflow-x: auto; white-space: nowrap`（实测将 `390px` 手机横向溢出从 `+358px` 降至 `0px`）。

---

## 二、性能优化：WebP 透明服务 + 根治 LCP 渲染延迟

### 1. 全站 WebP 透明服务（-665.7MB，PageSpeed `95 → 97`）
- **避坑**：`php:8.2-apache` 镜像里 `Imagick::queryFormats('WEBP')` 虽列出 WEBP（只读配置表），解码 JPEG 时却报 `NoDecodeDelegateForThisImageFormat`。**直接用 PHP GD**。
- **GD 转换配方**：`imagepalettetotruecolor($img)` + `imagealphablending($img, true)` + `imagesavealpha($img, true)` + `imagewebp($img, $webp, 82)`（`q82` 性价比最佳）。
- **工程护栏**：按 mtime 增量断点续跑 + 若 `.webp` 大于原图则丢弃保护 + 每 300 文件打印心跳 + `nohup` 后台跑。
- **零改 URL 透明服务（`wp-content/uploads/.htaccess`）**：检测 `HTTP:Accept` 含 `image/webp` 且对应 `.webp` 存在时内部重写并附 `[T=image/webp,L]`（无需 `mod_headers`）。
- **Cloudflare 必配**：在 CF 免费版加 Cache Rule 对 `/wp-content/uploads/` 设 **Bypass Cache**（或 Apache 开 `mod_headers` 输出 `Vary: Accept`），否则边缘缓存可能把 WebP 发给不支持的客户端。验真方式：`curl -sI -H "Accept: image/webp"` 看 `content-type: image/webp` 与实际 `transferSize`。

### 2. 移动端 LCP 渲染延迟根治（`8.0s → 2.2s`，TBT `4,100ms → 180ms`）
实盘教训：哪怕静态 HTML TTFB 仅 `0.2s`、图片 `<1.3s` 下完，移动 LCP 仍高达 `8–10s`——元凶是 **`5.5–7.4s` 的 Render Delay**！
- **四大罪魁与根治动作**：
  1. 首屏元素挂 `.js [data-reveal] { opacity: 0 }` 或 `.page-fade` 淡入动画 → **首屏严禁任何 `opacity: 0` 延迟显影**；
  2. 列表前 2 张商品主图加了 `loading="lazy"` → **首屏卡片去 lazy 并优先加载**；
  3. Hero 区域使用 `backdrop-filter: blur()` 拖死手机 GPU 合成 → **移除首屏 `backdrop-filter`**；
  4. 同步加载双 GTM（`~550KB`）+ Meta Pixel（`219KB`）+ Clarity（单次长任务 `776ms`）→ **CSS 置于所有追踪脚本之前，Meta Pixel 与 Clarity 延后至 `window.load` 挂载（保留同步命令队列防丢事件）**。
- **视频零首屏阻塞**：1:1 静音灯光演示短片控制在 `300–800KB`，一律 `preload="none"` + 独立静态 `poster`，首屏 `0 KB` 额外加载。

---

## 三、移动端 CRO 与 Clarity 录屏逐帧诊断实录

### 1. 绝不放过的 P0 交易与穿帮清单
- **简单商品加购撞 Cloudflare 403（致命 P0）**：静态生成脚本只为可变商品输出了 `#lw-product` JSON，简单商品输出 `null` → `main.js` 提前 `return` → AJAX 加购失效，回退到原始链接 `/?add-to-cart=<id>` → 直接撞 Cloudflare WAF 质询返回 `403`，整条结账断链且丢失 GA4/Ads/Meta 加购事件！
  - **解法**：简单商品照常输出带 `options: {}` 的产品 JSON；`[data-atc]` 监听移出变体判定分支；AJAX 异常时走 Woo Store API + 轻提示兜底，**绝不裸跳 `/?add-to-cart=`**。
- **全站清除测试/样板文案**：grep 清理 `"on the real store, ..."` 等克隆感致命措辞；逐张核对首页 Hero 轮播 `data-href`（曾发生 3 张轮播全跳同一 SKU）；核对博客作者显示名（把 `agent-publisher` 改为品牌编辑团队名，**保持 `user_login` 不动以免破坏 REST Application Password**）。
- **默认预选首推色 + 激活加购按钮**：不要让可变商品进站显示 `Select options` 灰态按钮；默认选中与主图一致的变体，直接亮出可点的高亮 `Add to cart — $XX.XX`。
- **0 评商品不自揭其短**：商品卡片与 H1 下方对 0 评 SKU 隐藏 `"No reviews yet"`；严禁造假评，但可透明展示带明确子型号标注的同系列真实买家实拍评价。

### 2. Clarity 录屏抓出的 6 大移动端真实杀手与修复（必测 `390×844`、`320×566`、`613×194` 横屏）
| 实盘录屏捕获的买家行为 | 根因定位 | 根治方案与验收实效 |
| :--- | :--- | :--- |
| 进站 15 秒秒退（点金色广告卡进来却看银色图） | 未解析 URL `?attribute_pa_color=` / `?variation_id=`，且存在 `/product/slug/ → .html` `301` | 前端 0 延迟读取 URL 参数切主图/色块/单价；GMC Feed `link` 直指 `.html?attribute_pa_color=` |
| 单客 4 分钟内反复退回 Google Shopping 连点 3–5 次我家不同款式，吃掉全天 1/3 预算 | 手机第一屏看不到颜色切换和同系列款式，买家把 Google 当我家选款菜单 | 将**金属质感色块圆点 + 带 30×30 缩略图的 `Style` 速切胶囊**提至首屏价格正下方，切换款式自动继承色系 → 站内 `$0` 免费逛完，退回重复扣费归 `0` |
| 买家反复戳静态「圣诞截单/物流说明」文案无反应，6 秒后离站 | 静态文本长得像可点击链接但无交互 | 升级为 `<details>` 可展开面板，展示处理/运输时效、破损包赔邮箱与政策直链 |
| `320×566` 小屏色块被吸底购买栏挡死；iOS 横屏 `613×194` 被固定顶/底栏挤剩 `~60px` 窄缝 | `.buy-bar` 初始即显示；横屏未卸载 sticky 头部与底部栏 | `.buy-bar` 仅在滑过主买框或 `scrollY > 120` 出现；低视口横屏媒体查询将 `.site-header` 退为 `static` 并隐藏固定底栏（`paddingBottom = 0`） |
| 买家在黑镜页点下方缩略图跳出 5 张银镜图；翻完 8 条长评价才看到对比表（0/13 访客滑到过） | 未做分色图库隔离；评论区全展开占 `2,682px` | 建立 `VARIANT_GALLERIES` 分色隔离（URL 预选与点色块同步重构缩略图）；评价默认折叠为前 3 条 + 展开键，**将对比表上提 `1,406px`**；Clarity 均滚深 `11.1% → 20.7%`（`+87%`）、活跃时长 `21s → 51s`（`+143%`） |
| 买家猛戳尺寸图无反应（Dead Click）；点 `›` 轮播拖慢 INP 至 `272ms`；关闭灯箱图位跳回第 1 张 | 无可缩放灯箱；`›` 代码合成触发缩略图 `.click()` 双击 | 重做 `.lw-rlb` 交互灯箱（左右滑 + 双指捏合/`2×` 缩放 + 去重 + 关闭反向同步主图帧），消除合成点击，视频播放时隐藏 `Tap to zoom` 与箭头，全站加 `format-detection=telephone=no` 防 Safari 误识别尺寸为电话 |

### 3. 视觉细节与本地化硬规则
- **彻底清剿中文/错标供应商图**：逐张肉眼检查全部变体图与图库——清掉淘宝中文贴片、错标放大倍数（`30X` 款混入 `10X` 图）、错标供电（插电款混入 `1000mAh battery` 图）以及熄灭发黑看不懂用途的数显屏（补点亮微距图）。
- **美区尺寸全面英制优先**：所有 `cm` 尺寸图叠印高清英寸胶囊（如 `7.9 in`、`8.4 in + 4.4 in`），`specs.json` 写 `lb / inches` 在前、公制括注在后。
- **结账页瘦身与防遮挡**：
  - Woo 销售与配送国家收口为 `United States`（去掉 250 国/州冗余下拉）；关闭结账页登录提醒与建号勾选；
  - 关掉无关欧洲本地通道（BLIK/EPS/Bancontact/Klarna/PPCP 欧洲 APM）与 Stripe 生产调试日志；
  - `/cart/` 与 `/checkout/` 自动隐藏悬浮 WhatsApp 绿球和底部导航栏，避免手机端固定栏盖住 Express Checkout（Apple Pay / Link / PayPal）；
  - 结账页顶部放 4 项安心背书（SSL 加密 / 30 天退换 / 2 年质保破损免费补发 / 美国可追踪物流）；
  - 侧滑购物车抽屉缩略图用 `loading="eager"`，标题取 Woo mini-cart 链接文本（保留颜色变体）而非旧 `img alt`。

---

## 四、价格促销陷阱、FTC 合规与评价治理

### 1. 折扣与免邮三大暗坑
1. **「优惠券反变贵」负优化陷阱**：`$55.90` 叠 `15%` 券后变 `$47.52`，跌破 `$49` 免邮门槛反而加收 `$9.95` 运费，**用券比不用券贵 `$1.57`**！
   - **双保险解法**：WooCommerce US `Free Shipping` 开启 **`ignore_discounts = "yes"`**（折前满 `$49` 即永久免邮），且主力款折后价也尽量锚在 `$49+`。
2. **全站常驻划线假原价风险（FTC `16 CFR 233.1` + Google Shopping）**：16/16 SKU 常年挂 `25%` 划线价再叠全自动 `15%` 券，存在虚假参考价合规风险。纯明价测试时必须同步：① 清除 Woo `sale_price`；② 从自动券 `excluded_product_ids` 排除明价商品（且在自动挂券逻辑中先判定 `cart_has_coupon_eligible_item()`，避免纯明价车弹无效券红字）；③ 同步在 GMC 促销活动过滤条件中排除对应 ID，保持卡片与站内价格 100% 一致。
3. **自动全站挂券掏空留资弹窗价值**：购物车人人自动享 `WELCOME15` 后，邮箱弹窗失去增量诱因（留资率暴跌）。弹窗必须给真实增量权益（如满额加赠/额外 `$5` / 买 2 件阶梯折），且**移动端禁用粗暴弹窗、桌面端延时 `≥45s` 并加视频播放/灯箱打开禁弹保护**。

### 2. 诚实节假日截单与政策零矛盾
- 四大政策页（Refund / ToS / Shipping / Privacy）上线前必须清除全部占位符与 Cloudflare 邮箱混淆坏链 `[email protected]`；免邮线、处理时间、送达天数、30 天退换、2 年保修与税前 USD 口径必须在顶栏/PDP/FAQ/政策页 **100% 一致**。
- 圣诞/节假日截单日按真实周期倒推（如处理 `1–2d` + 运输 `8–12` 工作日 = `9–14` 工作日），前端按实时日期自动切换截单文案，截单后用数字礼品卡（`$25/$50/$100`）承接送礼急单。

### 3. 外部买家评价合规导入与防垃圾四层盾（FTC `16 CFR 465` + Google Review Policy）
- **不可逾越的合规红线**：
  - 严禁伪造评价；
  - 从自家平台店（如 Temu）导入的真实买家评价必须设为 **`verified = 0`**，展示为 **`Marketplace Buyer`**（绝不冒充本站 `Verified Buyer`），且**严禁写入原生 `Product.aggregateRating` JSON-LD**（原生 JSON-LD 仅限本站自有真实订单评价）；
  - 清洗速卖通/平台式掩码昵称与机翻反义词，但 100% 保留真实评语与实拍图；涉及过慢旧物流（如早期海运 6 周）诚实下沉而非编造；跨型号共享评价前必须核验规格无虚假宣称（如目标页确实支持 10X），且前端显式展示同系列横幅与每条子型号标签。
- **Temu DOM 评价抓取实操坑**：Excel 单格 `32,767` 字符上限会静默截断 DOM 尾部，缺作者/星级/日期的残缺条直接丢弃；混淆类名下稳定锚点为 `avatar-eu.kwcdn.com` + `aria-label="in {Country} on {Mon D, YYYY}"` + `aria-label="N out of five stars"`；按 `author + content` 去重。
- **评论防刷与 Option 键名自证陷阱**：
  - 实盘遭遇 2 小时 9 条垃圾评论跨 3 个 `/24` 网段直打 `wp-comments-post.php`。审库时务必 `JOIN wp_posts` 区分 Woo 内部 `order_note`；
  - **游客结账站切勿开启 `verified-only` 评论限制**：既会把游客买家挡在评价表单外，又拦不住直打 POST 端点的脚本；
  - **防键名拼写自证陷阱**：写错 WP option 键名后立刻用同一错名 `get_option()` 验真会得出「假通过」——务必 `SELECT option_name FROM wp_options WHERE option_name LIKE ...` 核对真实键名并用隐身浏览器/curl 实测前端；
  - **四层防线**：Cloudflare WAF 对 `/wp-comments-post.php` 加 Managed Challenge（实测裸 POST 返 `403 cf-mitigated: challenge` 且 `probe_in_db=0`）→ 保持游客表单开放 → 首评人工审核（`comment_previously_approved=1`）→ `Verified Owner` 仅授本站实单。
