# 03 · LED 镜子独立站：双通道收款过审、服务器安全加固、Cloudflare WAF 与邮件通道

> 专属场景：美区 LED 化妆镜独立站 PayPal 中国区企业户 + Stripe 香港主体双通、fail2ban 两次断网事故、广告高峰 OOM 崩溃、Cloudflare 误杀 Googlebot 与 Resend 发信全链路实盘排障。

---

## 一、双通道收款：PayPal 中国区 + Stripe 香港主体

### 1. 铁律：建站第 1 天就并行申请支付
- 切勿等建站完成后再申请（Airwallex 对内地主体可能无理由拒审，切通道直接拖延上线数周）。
- Baymard 实证：支付方式缺失导致约 `18%` 可挽回弃单；仅有 PayPal 缺信用卡/Apple Pay/Google Pay 是独立站最大转化硬伤。
- **香港 Stripe 边界**：原生支持 USD 标价与扣款；默认结算港币，**需绑定美元银行账户以美元结算**；支持 Visa/MC/Amex/JCB、Apple Pay、Google Pay、Link、Alipay、WeChat Pay；**香港主体通常不支持 Klarna/Affirm（BNPL）**，站内不要乱挂 BNPL 徽章；国际卡费率约 `3.4% + 固定费`。

### 2. PayPal 中国区接入与 `ppcp v4.2+` 致命坑排障
- **中国区注册 ≠ 可提现收款**：还需额外通过 **PayPal 跨境人民币收款产品审核**。
- **中国区必须走手动凭据模式（跳过 OAuth 向导）**：中国区统一入驻在 `isuDone` 处常不触发 ppcp 回调导致凭据为空，且链接在 transient 中缓存过期 `referralToken`（重连前先清 `wp transient delete --all` 与 `ppcp_oauth_connection_details`）。正确做法：在 PayPal Developer 创建 **Merchant**（非 Platform）Live REST App，手动写入 `use_manual_connection = true`、`merchant_country = 'CN'`、`seller_type = 'business'`。
- **查 13 位 Merchant ID 别调 userinfo API**：`GET /v1/identity/oauth2/userinfo?schema=paypalv1.1` 不返回商家号。按官方路径在后台 *Account Settings → Business profile → Business information → PayPal Merchant ID（PayPal 商家号）* 查看。
- **核心状态机（4 个 WP option）**：
  - `woocommerce-ppcp-data-common`（4 个字段 `merchant_email` / `merchant_id` / `client_id` / `client_secret` **必须同时非空**才算已连接）；
  - `woocommerce-ppcp-data-onboarding`（`completed` / `setup_done` / `gateways_synced` 全 `true`）；
  - `woocommerce_ppcp-gateway_settings`（`enabled = yes`）；
  - `woocommerce-ppcp-data-payment`。
- **`ppcp v4.2.0+` 两大破坏性变更（线上血坑）**：
  1. **存储结构由对象改数组**：旧代码 `$d->use_sandbox` 读出 `null` 静默破坏校验——操作前先 `gettype()`，按数组 `$d['key']` 读写；
  2. **默认切 SDK v6 致手动对接全站按钮消失**：报错 `[ppcp-sdk-v6] eligibility check failed SdkInitError` 并在 `/cart/` 渲染出空白黑框。**根治**：部署 mu-plugin（如 `lw-ppcp-sdk-v5.php`），对 filter `woocommerce.feature-flags.woocommerce_paypal_payments.sdk_v6_enabled` 返回 `false`，回退 SDK v5 即刻恢复零报错渲染。
- **「There are no payment methods available」三层源码排障链**：
  1. Onboarding 层：`needs_setup()` 阻止注册网关 → 补齐 3 个 onboarding 布尔值；
  2. 币种与门店层：检查 `woocommerce_currency = USD`（偶发回落 CNY）与 `woocommerce_coming_soon = no`；
  3. **`DisableGateways::disable_all_gateways()` 静默杀手**：`merchant_email` 为空或格式不合法时静默禁用所有 PayPal 网关且后台零报错！
- **通过 PayPal 中国区「网站未集成 PayPal」审核拒件**：审核员看的是**未登录买家前台截图**，不是 `wp-admin`。因补件口往往**仅限上传 1 张图片且无文字框**，用脚本将简明说明 + 3 张隐身买家截图（商详页按钮 + 结账页 Express 区 + 填好美国测试地址选中 PayPal 支付项）竖拼为一张高清长图上传，并将 PayPal 商家资料网址对齐裸域名。

### 3. Stripe 香港主体接入与 5 步双边验收
- **手动写 Key（免 OAuth）**：`woocommerce_stripe_settings` 中填 `secret_key`/`test_secret_key` 即可。**严查前缀**：`sk_live_` 才是完整标准密钥；误填受限密钥 `rk_live_` 会导致 Webhook 等 API 静默权限失败。
- **API 建 Webhook（24 个精确事件）**：端点 `https://<domain>/?wc-api=wc_stripe`，直接从 `class-wc-stripe-webhook-handler.php` 提取 24 个 `case` 事件通过 `POST /v1/webhook_endpoints` 创建（signing secret 仅返一次）；Live 与 Test 独立端点、分存 `webhook_secret` 与 `test_webhook_secret`，保留 Test 密钥方便快速回滚。
- **Apple Pay 域名校验 Nginx 放行（必做）**：若 Nginx 有 `location ~ /\. { deny all; }`，会直接 `403` 拦截 Stripe Apple Pay 域名验证文件，废掉 65%+ 美区 iPhone 一键付款！必须在其前方放行：
  ```nginx
  location ^~ /.well-known/apple-developer-merchantid-domain-association {
      allow all;
      default_type text/plain;
  }
  ```
  并实测 `HEAD` 与 `GET` 均返 `HTTP/2 200`。
- **5 步双边验收 SOP**：① `GET /v1/account` 验 `country=HK`、`charges_enabled=true`、`payouts_enabled=true`；② 隐身浏览器验 Express + 信用卡且 Live 模式下无 Test Mode 徽章（**注意：WP-CLI 下 `is_available()` 因 `!is_ssl()` 必然假阴性，必须真浏览器验**）；③ 对账订单号、`transaction_id` 与分位金额；④ 查真实状态项 `wc_stripe_wh_last_success_at`（裸 curl 端点返 `400 signature_invalid` 即证验签工作）；⑤ Test 单发起 API 退款验 `charge.refunded` ~12s 自动改单为 `refunded`。
- *自动化 QA 提示*：Stripe 卡号框在跨源 `iframe[title="Secure payment input frame"]` 内，沙箱截图常将其渲染为纯蓝/黑方块，务必真浏览器复核。

---

## 二、服务器防崩与四层安全加固（Cloudflare 免费版 SOP）

### 1. 开投广告前必做的资源底线（防 OOM 死亡螺旋）
- **事故链路**：广告并发流量 + `wp-admin` 操作 → MariaDB `buffer_pool`（96M）堵死 → PHP worker 撞 120s 超时丢单 → Apache 堆积 → 容器破 `512M` 触发内核 OOM Killer（且无 Swap）→ 负载飙至 `46` 全站失联。
- **投流前硬配置**：WP 容器内存 `512M → 1G`；MariaDB `buffer_pool 96M → 256M`（容器 `640M`）；宿主机挂 **`2G` Swap**（`swappiness=10` 写进 `/etc/fstab`）。急救：`docker restart <wp>`（~2 分钟恢复，Action Scheduler 自动续跑）。

### 2. fail2ban 两次断网事故与安全封禁铁律
- **根因**：首次启动 fail2ban 全量回放历史日志（9MB Nginx + 数月 SSH journal）→ 连续插入数千条单条 `iptables` 规则 → netfilter 全局锁风暴 → **HTTP 与 SSH 同时卡死 12 分钟（连续两次需 VPS 控制台硬救援）**。
- **铁律**：
  1. 高量封禁必须用 **`ipset`（O(1)）** 并注意 Docker 的 **`DOCKER-USER`** 链；
  2. 自写增量封禁脚本必须守四条护栏：仅增量游标不回放、白名单排除、单次最多封 `30` IP 熔断、`iptables -C` 幂等检查；
  3. **绝不能误封 Cloudflare 边缘 IP**：白名单必须自动拉取 `cloudflare.com/ips`（14 IPv4 + 6 IPv6 段）；套上 CF 橙云后应退役源站自动封禁，把封禁前移至边缘。

### 3. 四层安全架构与 Cloudflare 免费版坑位
1. **源站开橙云前必配真实 IP**：用 `cloudflare.com/ips` 生成 `/etc/nginx/conf.d/00-cloudflare-realip.conf`（`real_ip_header CF-Connecting-IP`），否则 Nginx 看到的都是 CF 边缘 IP，瞬间击穿所有 IP 白名单。
2. **源站隔离与止噪**：
   - `00-default-drop.conf` 对直接扫裸 IP / 非本站 Host 的请求直返 `444`；
   - **拆分独立 vhost 日志**（`/var/log/nginx/<site>.access.log`），与同机其他站/扫描彻底隔离；
   - `location = /wp-login.php` 仅放行站主 CIDR + 本机回环（外网返 `403`，买家走 `/my-account/` 零影响）；
   - **上线立刻关闭 WooCommerce 我的账户注册门**（`woocommerce_enable_myaccount_registration = no`）——新域名上线 `24–48h` 即遭批量假账号轰炸（关入口远胜加验证码，游客结账保留）。
3. **Cloudflare 免费版正确配法**：
   - DNS：根域 + `www` 橙云；**MX 与发信子域 NS 一律灰云（DNS Only）**；
   - SSL/TLS：**Full (Strict)**（绝不用 Flexible 防重定向死循环）+ Always Use HTTPS；
   - **🚨 致命暗坑——必须关闭 `bot_management.ai_training: "block"`**：CF 托管规则「Block AI training crawlers」实盘曾**把真正的 `Googlebot/2.1`（`66.249.70.*`）返回 HTTP 403**，直接打断 `/sitemap.xml` 与商品页收录！**修法**：设 `ai_training: "disabled"`（保留 `fight_mode: true`），改用 `robots.txt` 控制 AI 爬虫；
   - Rate Limiting：`/wp-login.php` >10 次 / **10s**（免费版固定 10s 窗口）→ Block；
   - WAF 自定义规则：拦截 `/.env`、`/.git`、`.s3cfg`、`wp-config.php.`、`/.yarnrc`、`/yarn.lock` 与 `xmlrpc.php`；对 `/wp-comments-post.php` 加 Managed Challenge；若对 `/?add-to-cart=` 加防护，必须限定「空 Referer 且无 `woocommerce_*` Cookie」且确保前端 AJAX 永不回落该 URL；
   - 上线后 5 点实测：`/.env` 返 `403 + cf-ray`；外部连打 `/wp-login.php` 12 次见 `403 → 429` 接力；WebP 经 CF 字节数不变；Nginx 记真实访客 IP；`/`, `/shop`, `/my-account` 全 `200`。

---

## 三、邮件通道（Resend SMTP）与表单反垃圾

- **先探出站端口再配置**：云 VPS 常封 SMTP 出站，先测 `timeout 8 bash -c "echo > /dev/tcp/smtp.resend.com/465" && echo OK`（测 `465 / 587 / 2587`）。
- **15 行 mu-plugin 替代臃肿插件**：API Key 写进 `wp-config.php` 常量（绝不进 DB/Git），挂 `phpmailer_init`；**端口映射**：`465` 隐式 TLS 配 `SMTPSecure = 'ssl'`，`587` STARTTLS 配 `'tls'`。Resend 免费版 100 封/天、3,000 封/月。
- **发件人身份与最短钱路**：
  - 小站用 **`support@<domain>`** 替代 `no-reply@`（买家可直回提升域名信誉；表单设置 `Reply-To: <客户邮箱>`）；
  - 表单线索通知**直发站主真实收件箱**，不要经 `info@ → MX → Cloudflare 转发 → 收件箱` 多跳，防止中继静默丢线索。
- **全局品牌页脚与邮件 Logo 坑**：
  - 用单点 `wp_mail` filter（优先级 20）覆盖全站邮件；纯文本转 HTML 必须包 **`nl2br(esc_html($msg))`** 防表单输入 XSS；
  - 邮件客户端屏蔽 `<svg>`，需用 `@2x` 绝对路径 HTTPS PNG。macOS `qlmanage` 渲染含 `<text>` 的 SVG 时会因字体回退静默裁切字尾并带不透明白底——正确做法是仅渲染纯矢量图形图标 + PIL 精准绘制字标后合成。
- **零插件表单反垃圾阶梯**：CF7 内置 `[quiz]`（5 道随机算术题，服务端校验）实盘拦截 **`162/162`** 垃圾提交（清垃圾记得到 Flamingo 数据库清，不只清邮箱）。升级阶梯：`CF7 [quiz]` → Cloudflare Turnstile → Nginx 接口限流 → Akismet。
