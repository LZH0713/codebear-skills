# Temu 全后台路由地图、多店会话隔离与 `browser-harness` 静默采集指南

> 本手册固化了 Temu 全托商家中心（`agentseller.temu.com`）已实测验证的完整体检页面清单、多店串店识别规律、常见受限权限路由及纯后台零抢窗 CDP 写法。

---

## 一、全后台 5 批次体检路由清单（均支持纯只读采集）

| 批次 | 键值名 | 页面目标与实测 URL | 核心采集字段 |
| :---: | :--- | :--- | :--- |
| **B1** | `site_main` | `https://seller.kuajingmaihuo.com/settle/site-main` | 顶部黄色预警条：`总待缴费金额(CNY)` 与停揽催缴文案 |
| **B1** | `home` | `https://agentseller.temu.com/` | 在售数、今日/近 7 日销量、商品流量数、`JIT 24h`/`JIT转备货` 发货率、上新漏斗 8 节点、近 7 日账户流入、近 30 天同类型店铺收入排名、4 项层级因子（V1–V5）、消息中心告警 |
| **B2** | `govern_dashboard` | `https://agentseller.temu.com/govern/dashboard` | 合规信息/实拍图/GPSR 不符数量、海关属性维护、类目错放待纠正、EPR 计费信息 |
| **B2** | `upload_qual_best` | `https://agentseller.temu.com/govern/upload-qualifications?uploadStatusList=1,3&goodsStatusList=0,1&isBestSelling=true` | 热销款上传失败/待上传资质及对应禁售国家（`Ecodesign`/`EU Energy Label`/`CE-RoHS`/`EU DoC`/`UKCA`） |
| **B2** | `live_photos_onsale` | `https://agentseller.temu.com/govern/compliant-live-photos?checkTypeStatusList=1,4,7&goodsStatusList=1,2` | 在售商品标签实拍图待上传、标签异常、不符 GPSR 明细 |
| **B2** | `info_supp_best` | `https://agentseller.temu.com/govern/information-supplementation?taskStatusList=2,5&goodsStatusList=1,2&isBestSelling=true` | 热销款待补充合规信息（`电池二维码`、`有可拆卸灯泡吗`、`韩国公示信息`、`其他合规信息`） |
| **B2** | `cat_correct` | `https://agentseller.temu.com/govern/goods-category-correct?status=0` | 类目错放待纠正 SPU 明细 |
| **B2** | `mall_appeal` | `https://agentseller.temu.com/mmsos/mall-appeal.html` | 订单/商品违规申诉记录、罚金（CNY）、申诉状态（如 `超时关闭申诉`） |
| **B2** | `fund_limited` | `https://agentseller.temu.com/labor/limited/list` | 全部资金限制明细及原因金额（推广准备金、EPR、售后、揽收、未发履约等） |
| **B2** | `error_message` | `https://agentseller.temu.com/main/error-message` | 历史与近期审核失败/异常通知全量 |
| **B3** | `deliver_examine` | `https://agentseller.temu.com/wms/deliver-examine-board` | 发货表现评估周期、评级（较差 C / B / A）、限制提现状态、揽收减免取消金额、及时率与虚假发货率精确违约单号与 SKC |
| **B3** | `sale_manage` | `https://agentseller.temu.com/stock/fully-mgt/sale-manage/main` | 全部在售/在管 SKU 销量、加购、Temu 仓内可用/预占用/不可用/已发货/待发货、卖家仓库存、建议备货量、可售天数与断货/JIT 倒计时标签 |
| **B3** | `sale_out_board` | `https://agentseller.temu.com/stock/fully-mgt/sale-manage/board/sku-sale-out` | 近 30 天售罄指标、已售罄 SKU 数及占比、预估近 7 天销售损失金额 |
| **B4** | `aftersales_info` | `https://agentseller.temu.com/main/aftersales/information` | 售后记录总数、SKU 品质分（如 `40.53`）、售后处理倍数（重点抓 **3x / 5x**）、具体故障/缺件/破损原因 |
| **B4** | `evaluate_list` | `https://agentseller.temu.com/main/evaluate/evaluate-list` | 评价总数、中差评与低星评论文本（重点看**无印白盒、颜色色差、功能误导、配件损坏**） |
| **B4** | `goods_list` | `https://agentseller.temu.com/goods/list` | 全部 / 在售中 / 未发布 / 已下架终止 / 已删除计数，标题、类目、说明书 PDF 状态（处理成功 vs 处理失败）与单日发品额度 |
| **B5** | `newon_select` | `https://agentseller.temu.com/newon/product-select` | 上新待确认（含 `更新待确认 XX小时后自动确认`、`违规待整改`、`商品流量近期有下降`）、待修改、待寄样、价格待确认、已作废老 SKU |
| **B5** | `compete_manager` | `https://agentseller.temu.com/newon/compete-manager` | 商品价格管理（成功 / 待确认 / 拒审情况） |
| **B5** | `rrp_center` | `https://agentseller.temu.com/goods/recommended-retail-price` | 建议零售价（RRP）待填写 / 待确认 / 已提交计数及 2 天自动采用参考价通知 |
| **B5** | `flow_grow` | `https://agentseller.temu.com/main/flow-grow` | `流量待增长`、`短期增长中`、`长期增长中` 计数，含 `全球Best Seller` 潜力增长 SKU |
| **B5** | `act_data_full` | `https://agentseller.temu.com/main/act/data-full` | 近 7 日活动成交额、环比涨跌、活动销量、访客数、点击率（CTR）与支付转化率（CVR） |
| **B5** | `marketing_activity` | `https://agentseller.temu.com/activity/marketing-activity` | 自动报名商品数、到期日、自动报名失败数、新商品自动报名开关、活动库存即将售罄数、活动即将结束数 |
| **B5** | `marketing_tools` | `https://agentseller.temu.com/activity/marketing-tools` | 单品优惠券进行中与历史数量、创建优惠券门槛覆盖度 |
| **B5** | `retrieval_board` | `https://agentseller.temu.com/goods/retrieval-board` | 在售占比同行分位、高潜力但已断货/纯 JIT 的「待处理历史商品」及预估月均损失 |
| **B5** | `labor_settle` | `https://agentseller.temu.com/labor/settle` | 预估待结算销售额、结算中款项、已到账销售回款 / 销售冲回 / 非商责补贴 |
| **B5** | `ads_temu` | `https://ads.temu.com/index.html?adAreaOverride=2&source=2&seller_source=11` | 核验广告后台是否已登录、是否有活跃消耗或仅停留在登录页 |

---

## 二、多店会话分裂与权限受限页面处理

### 1. 多域会话隔离铁律
Temu 商家后端由多个域名拼装，当用户在 `seller.kuajingmaihuo.com` 切换店铺后：
- **`agentseller.temu.com`（全托全球主站）** 通常立刻切为目标店铺；
- **`agentseller-us.temu.com`（美区半托站）** 与 **`seller.kuajingmaihuo.com` 部分子路径**（如 `/wms/qc-detail`、`/labor/account`）常依然保持原店铺登录态；
- **`ads.temu.com`** 独立鉴权，常见未登录态重定向 `login.html`。

因此，采集脚本必须在每一页读取完整文档文本后立即执行双重校验：
1. `isTargetShop`: 页面明确出现目标店铺名称，且**不出现**排除店铺名称；
2. `noPermission`: 页面包含 `该区暂无权限` / `暂无权限访问` 等鉴权阻断文案。

### 2. 6 个常见「该区暂无权限」受限页面与替代数据源

| 受限路由 | 平台表现 | 纯只读交叉替代路径 |
| :--- | :--- | :--- |
| `/main/flux-analysis`（流量分析） | `该区暂无权限` | `home` 流量品数 + `main/flow-grow` + `main/act/data-full` 活动访客/点击 + `newon/product-select` 流量下降标 |
| `/main/data-center/goods-data`（商品数据） | `该区暂无权限` | `stock/fully-mgt/sale-manage/main` 全量近 7/30 天销量、加购与可售天数 |
| `/main/hot-sale-rank`（热销榜） | `该区暂无权限` | `sale_manage` 点击「近30天」降序排序 + `upload-qualifications?...&isBestSelling=true` 热销标 |
| `/main/evaluate/evaluate-summary`（评价概览） | `该区暂无权限` | `main/evaluate/evaluate-list` 总评价数、单条评星与文本 + `sale_manage` SPU 评分 |
| `/main/performance-info`（绩效信息） | `该区暂无权限` | `wms/deliver-examine-board`（考核周期评级与违规单号）+ 首页履约率卡片 |
| `/govern-platform/punishment/qe-punishment`（违规惩罚） | `该区暂无权限` | `mmsos/mall-appeal.html` + `labor/limited/list` + `main/aftersales/information`（处理倍数） |

---

## 三、`browser-harness` 全后台静默采集安全规范

1. **绝不抢占前台窗口**：
   - 创建临时后台标签页**必须**传 `background=True`：`tid = cdp("Target.createTarget", url="about:blank", background=True)["targetId"]`。
   - 至少 `time.sleep(1.0)` 等待渲染页初始化，再调用 `sid = cdp("Target.attachToTarget", targetId=tid, flatten=True)["sessionId"]` 获取隔离会话。
   - **硬禁 API**：严禁 `switch_tab(..., activate=True)`、`activate_tab(...)`、`Target.activateTarget`、`Page.bringToFront` 或 `osascript` 切焦点。
2. **所有 CDP 操作锁定 `session_id=sid`**：
   - 使用 `Page.navigate(url=..., session_id=sid)` 跳转目标路由，等待加载完后通过 `Runtime.evaluate(expression=JS, returnByValue=True, session_id=sid)` 读数；
   - 若某页面在隐藏态出现图表/表格虚拟滚动未渲染，仅对当前 `sid` 启用 `cdp("Emulation.setFocusEmulationEnabled", enabled=True, session_id=sid)`；
   - `Runtime.evaluate` 内 JS 必须做空安全保护：`(document.body && document.body.innerText) || ""`。
3. **强制回收临时页**：
   - 无论采集成功或中途报错，必须在 `atexit` / `finally` 中调用 `Target.detachFromTarget(sessionId=sid)` 与 `Target.closeTarget(targetId=tid)`，报告前通过 `list_tabs()` 复核零残留。
