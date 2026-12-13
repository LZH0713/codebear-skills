# `browser-harness` 全后台静默自动化与 Lotmi 实时 API 速查手册

> 操作 `seller.lotmi-market.com` 时，**直接使用已登录会话的后台隐藏标签页 + 官方 JSON API**，比靠页面 DOM 渲染快 10 倍、零抢占前台窗口，且彻底避免隐藏标签页 React 图表节流导致的空数据问题。

---

## 一、全后台静默与多店防串店铁律

1. **零抢前台窗口**：
   - 优先附着已存在的后台隐藏标签页（确认 `document.visibilityState === 'hidden'`，**绝不触碰** `messenger`、`warehouse` 及用户当前可见标签页）；
   - 若当前无后台标签页，一律使用 `cdp("Target.createTarget", url="...", background=True)` 新建隐藏标签，并**在 `finally:` 中用 `Target.closeTarget` 关闭本次新建的临时标签页**；
   - **硬禁 API**：严禁调用 `switch_tab(..., activate=True)`、`activate_tab(...)`、`Target.activateTarget`、`Page.bringToFront` 或 `osascript` 切前台；
   - 若需操作前端表单（如 CPC / 评价收集弹窗），对单个后台 `session_id` 调用 `cdp("Emulation.setFocusEmulationEnabled", session_id=sid, enabled=True)` 即可正常触发 React 渲染与输入事件，无需切前台。
2. **`browser-harness` 常见调用细节**：
   - 电脑重启或 IPC 断开时，直接通过 CLI `browser-harness <<'PY' ... PY` 调用会自动唤醒桥接；若 Chrome 弹出原生 `Allow remote debugging?` 弹窗，**严禁代点或绕过**，应立刻停下来提示用户手动点击允许。
   - 使用 `browser_harness.helpers` 时，`cdp()` 的会话参数名是 **`session_id`**（蛇形命名，不是 `sessionId`！传错会把 JS 静默发到当前默认标签页）。
   - `Target.createTarget` 刚创建后的前 0–500ms 处于 `about:blank` 匿名源，直接读 `document.cookie` 会抛 `SecurityError`——必须先判断 `location.href.includes('seller.lotmi-market.com')` 再读 Cookie。
3. **双店/多店防串店技术红线**：
   - 任何 API 请求必须同时校验 `document.cookie` 中的 `sc_company_id === "<TARGET_COMPANY_ID>"`（严禁脚本擅自修改共享 Cookie！），并在所有请求头显式传入：
     ```json
     {
       "content-type": "application/json",
       "x-o3-company-id": "<TARGET_COMPANY_ID>",
       "x-o3-app-name": "seller-ui",
       "x-o3-language": "zh-Hans"
     }
     ```
   - 任何写操作前后，核对目标店与非目标店（如另一店铺 `company_id`）均未发生意外变动。

---

## 二、Lotmi Seller UI 实测官方 JSON API 速查表

> 所有请求均在后台 `seller.lotmi-market.com` 标签页内用 `fetch(url, { credentials: 'include', headers })` 发起。

### 1. 流量与转化漏斗（零 DOM 延迟，按莫斯科自然日统计）
- **汇总接口**：`POST /api/site/seller-analytics/charts/v3/table/totals`
- **单品明细**：`POST /api/site/seller-analytics/charts/v3/table/by_sku`
- **已验证可用请求体与关键指标名**：
  ```json
  {
    "company_id": "<COMPANY_ID>",
    "current_period": { "date_from": "2026-12-12", "date_to": "2026-12-12" },
    "metrics": [
      "total_views", "search_views", "pdp_views",
      "hits_search_to_cart", "hits_pdp_to_cart",
      "conv_search_views_to_pdp", "conv_pdp_views_to_cart",
      "ordered_units", "sold_revenue", "search_position"
    ],
    "filters": {},
    "limit": 50,
    "offset": 0,
    "sort": { "key": "total_views", "order": "DESC" }
  }
  ```
- **避坑要点**：
  - `by_sku` 强制要求 `sort.key` 必须出现在 `metrics` 数组中（否则返回 `400 metrics must contain sort`），返回列表字段名为 **`items`**（不是 `rows`）；
  - **加购字段大坑**：v3 接口的 `to_cart` 往往返回 `0` 或不返回，**真实加购数必须同时读 `hitsPdpToCart`（`hits_pdp_to_cart`）与 `hitsSearchToCart`（`hits_search_to_cart`）**！

### 2. 实时订单与店铺健康核验
- **首页实时状态（判别是否破首单）**：`GET /api/composer-api.bx/page/json/v2?url=/app/dashboard/main`
  - 0 单新店响应中包含 `"在第一批订单之后"` 占位提示；一旦出单该状态实时切换。
- **顶部通知计数**：`POST /api/composer-api.bx/_action/getHeaderNotificationCounters`（`{}`），可查 `customers` / `support` / `main` 未读数。
- **商品各状态汇总**：`POST /api/site/product/list/summary-count`（`{ "company_id": "<COMPANY_ID>" }`）
  - 返回 `visibilities`：`0` = 所有、`1` = 销售中、`2` = 准备销售、`6` = 错误、`7` = 待修改。
- **店铺头像 LOGO 审核状态**：`POST /api/seller/settings`（`{ "company_id": "<COMPANY_ID>", "file_format": 1 }`），核验 `PENDING` → `ACCEPTED`。
- **免费版橱窗配额**：`GET /api/showcase/limits`（确认 `SUBSCRIPTION_TYPE_NONE` 免费状态）。

### 3. 实时价格指数、补贴检测与原子调价
- **32 款实时价格指数 + 竞品链接 + 平台补贴检测**：
  - `POST /api/pricing/item-price-index/v1/get-items-indexes-by-skus-with-url`
  - Payload：`{ "company_id": <INT>, "skus": [<INT>, ...], "sync": true }`
  - **硬限制**：每批最多传 **`10` 个 SKU**（需按 10 个分批请求）！
  - 返回关键字段：`colorIndex`（`GREEN`/`YELLOW`/`RED`/`WITHOUT_INDEX`）、`greenPrice`、`marketingSellerPrice`、`marketingPrice`、`marketingOaPrice`、`ozonIndexData.minPrice` / `minCompetitorUrl` / `priceIndexValue`、`externalIndexData.minPrice`（Wildberries 竞品价）。判断平台补贴是否激活只需看 `marketingSellerPrice > marketingPrice > 0`。
- **读取商品完整价格与底价锁**：
  - `POST /api/seller-price-api/front/v1/get-items-price-list`
  - Payload：`{ "companyId": "<COMPANY_ID>", "itemIds": ["<ITEM_ID>", ...] }`
  - 核验 `price`、`oldPrice`、`minPrice`、`netPrice`、`coinvest.enabled` 及 **`minPriceForAutoActionsEnabled`（`enabled` + `expiredAt`）**。
- **单品/批量原子调价（不破坏底价锁）**：
  - `POST /api/seller-price-api/v1/price-batch-set`
  - **必填 `user_name`**：需从当前已登录页面（如 `localStorage`、全局状态或 `GET /api/composer-api.bx/page/json/v2?url=/app/prices/manager` 中的 `userId`）读取当前数字用户 ID，传空会报 `400 Username is empty`；
  - Payload：
    ```json
    {
      "company_id": "<COMPANY_ID>",
      "currency": "CNY",
      "source": "api_price_set_v2",
      "user_name": "<NUMERIC_USER_ID>",
      "prices": [
        {
          "item_id": "<ITEM_ID>",
          "price": "238",
          "old_price": "369",
          "min_auto_price": "232",
          "net_price": "142"
        }
      ]
    }
    ```
  - **调价护栏**：若新 `price` 低于旧 `min_auto_price`，务必同步安全下调 `min_auto_price`（仍守正利润）；提交后等待 `15s` 重查 `get-items-price-list`（确认 `minPriceForAutoActionsEnabled.enabled === true`）与 `get-items-indexes-by-skus-with-url`（确认翻绿）。
- **竞品低价复查申诉**：`POST /api/complain-price-service/front/v4/complain`（仅对滞后超 24–30h 异常低价提 `wrong_price`，仅对肉眼核实确为不同模具/规格的错配链接提 `not_my_product`）。

### 4. 商品详情读写与仓库备货时效修改
- **商品完整详情读取与更新**：
  - `POST /api/v1/products/get-by-id`（核验审核状态 `state`/`mod`、`content_rating`、图片、双视频 `master.m3u8`、Rich Content `11254`、标签 `23171`、俄语 PDF `8789`/`8790`、俄语说明 `10996=82352`）
  - `POST /api/v1/item/update`（更新前务必以单款金丝雀验证，防 NLP 拒审或 URL 敏感词拦截）
- **仓库列表与首公里备货 SLA（`5 天 → 2 天`）**：
  - 查询：`POST /api/site/logistic-service/v2/warehouse/list` & `POST /api/site/logistic-service/ogl/warehouse/first-mile/get`
  - 修改：`POST /api/site/logistic-service/ogl/warehouse/first-mile/set`（`cutin_time: 6840` = 5 天内 / `18:00`；**`cutin_time: 2520`** = 2 天内 / `18:00`）。

### 5. 前端 React 表单静默填写要点（推广建单 / 评价收集）
- Lotmi 前端输入框多为受控 React 组件，不能直接 `el.value = ...`，需用原生属性描述符触发：
  ```javascript
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
  setter.call(el, value);
  el.dispatchEvent(new Event('input', { bubbles: true }));
  el.dispatchEvent(new Event('change', { bubbles: true }));
  ```
- **注意选择器陷阱**：部分文本输入框 HTML 上没有显式写 `type="text"` 属性，用 CSS `input[type="text"]` 会漏选，应改为 `[...document.querySelectorAll('input')].filter(el => el.type === 'text' || el.type === 'number')`。
- **掩码数字框（如 CPC 周预算）**：赋值前务必先读 `el.value`，需要修改时通过 `focus() + select()` 配合 CDP `Input.dispatchKeyEvent(Backspace)` + `Input.insertText` 写入，并在点击提交按钮前**严格断言数值与复选框状态**。
