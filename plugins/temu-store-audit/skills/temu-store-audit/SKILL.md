---
name: temu-store-audit
description: Temu 跨境全托（`agentseller.temu.com`）与多店体系全后台静默只读体检及诊断报告工作流：多店会话防串店校验（拦截跨站域残留会话）→ 首页大盘/四因子层级（V1–V5）/上新漏斗与待缴账单核查 → 合规中心/热销款资质与 GPSR 实拍图/类目纠偏/资金限制/违规申诉排查 → 发货表现考核（C 级限制提现/延迟与虚假发货单号）/销售管理按近 30 天销量倒序与 22 列严格对齐解析/售罄与下架挽回看板 → 售后品质分与 5 倍赔付惩戒 SKU/评价口碑/全店商品结构 → 上新生命周期（更新待确认/违规待整改/流量下滑）/RRP 建议零售价 2 天自动采用倒计时/流量成长/活动转化漏斗 → 输出含 P0/P1/P2 分级、Mermaid 根因传导图、主力 SKU 健康度矩阵与 14 天修复路线图的 Markdown 诊断报告。凡用户要求“给 Temu 店铺做体检/诊断”、“诊断一下 Temu 全托店/某店有什么问题”、“查 Temu 为什么排名倒数/V5/限制提现/资金冻结”、“核查热销款断货与合规禁售”、“输出 Temu 店铺诊断报告”时使用。
---

# Temu 店铺只读体检与诊断报告 Skill（`temu-store-audit`）

> **适用范围**：Temu 跨境全托商家中心（`https://agentseller.temu.com`），支持多店后台同框登录环境下的会话防串店体检。  
> **核心理念**：**100% 纯只读零写入 · 全后台静默零抢窗 · 每页强验目标店防串店 · 销售管理 22 列严格对齐防误读 · 证据驱动产出 P0/P1/P2 分级与 14 天可执行修复路线图**。

---

## 一、6 阶段体检实战地图

| 阶段 | 核心排查目标 | 参考与脚本 |
| :---: | :--- | :--- |
| **Stage 0** | **前置门禁**：锁定目标店铺名、多域防串店规则（全托 `agentseller.temu.com` vs 美区半托 `agentseller-us.temu.com` vs 主体平台 `seller.kuajingmaihuo.com`）、只读零改动约束 | [urls-and-silent-cdp.md](./references/urls-and-silent-cdp.md) |
| **Stage 1** | **大盘与欠费风险**：首页 KPI、同类型店铺收入排名与 4 因子层级（V1–V5）、上新漏斗积压分布、`settle/site-main` 履约账单停揽风险与全量侧边栏路由抓取 | `scripts/temu_store_audit.py --batches 1` |
| **Stage 2** | **合规、冻结资金与违约**：合规总览（GPSR/EPR）、热销款上传失败资质与缺项合规、标签实拍图、类目纠偏、资金限制明细、违规申诉与异常消息 | `scripts/temu_store_audit.py --batches 2` |
| **Stage 3** | **履约考核、热销库存与断货挽回**：发货考核评级与延迟/虚假发货单号、`JIT 转备货发货率`、销售管理（按近 30 天销量降序）、售罄损失看板与下架挽回看板 | `scripts/temu_store_audit.py --batches 3,5` |
| **Stage 4** | **售后赔付倍数、差评口碑与商品盘子**：售后管理（识别品质分 40–50 触发 3x–5x 倍数的毒瘤 SKU）、商品评价口碑与商品列表全量结构 | `scripts/temu_store_audit.py --batches 4` |
| **Stage 5** | **上新卡点、RRP 与流量活动漏斗**：上新生命周期（`更新待确认` 倒计时 / `违规待整改` / `流量下降`）、RRP 2 天自动接管、流量成长池、活动点击/转化漏斗与广告态 | `scripts/temu_store_audit.py --batches 5` |
| **Stage 6** | **列对齐验数、零残留复核与出报告**：用解析器按 22 列契约核准全部数值、剔除跨店/无权限噪声、确认 Chrome 无临时标签页残留，输出标准报告 | `scripts/parse_audit_json.py` + [report-template.md](./references/report-template.md) |

---

## 二、Temu 店铺体检 10 条铁律红线

1. **100% 纯只读零改动铁律**：体检过程**绝不执行任何写操作**（严禁改价、调库存、点「确认」RRP/更新待确认、缴账单、提申诉、下架商品或报名活动）。只读诊断报告交付后，由用户明确拍板再分步操作。
2. **全后台静默零抢窗口**：使用 `browser-harness` 时，一律通过 `cdp("Target.createTarget", url="about:blank", background=True)` 新建隐藏标签页并配合 `Target.attachToTarget(flatten=True)` + `session_id` 驱动，任务结束由 `finally`/`atexit` 自动关闭新建标签页；**严禁**省略 `background=True`，**严禁**调用 `activate=True`、`activate_tab`、`Target.activateTarget`、`Page.bringToFront` 或 `osascript` 抢占用户前台窗口。
3. **多域串店强校验与噪音剔除**：当同一浏览器登录多家店铺（如 `HomeCarer` 与 `LANG YUN`）时，在 `seller.kuajingmaihuo.com` 点击某店「进入」通常只切换 `agentseller.temu.com`（全托域），而 **`agentseller-us.temu.com` 与 `seller.kuajingmaihuo.com` 的子页（如 `wms/qc-detail`）往往仍停留在另一家店铺会话**。抓取脚本必须每页校验右上角店名与反查排除店名，凡不匹配目标店的页面**一律丢弃并在报告数据边界中透明声明**。
4. **子账号权限边界透明披露**：Temu 子账号在部分运营/绩效/处罚页（如 `/main/performance-info`、`/main/flux-analysis`、`/main/data-center/goods-data`、`/main/hot-sale-rank`、`/main/evaluate/evaluate-summary`、`/govern-platform/punishment/qe-punishment`）常返回 **`该区暂无权限`**。绝不补造或猜数，必须在报告开头列出受限清单，并自动降级为从「销售管理 + 活动数据 + 流量成长 + 下架挽回看板 + 评价/售后列表」交叉取数。
5. **`sale_manage` 22 列严格对齐，严禁错列误读**：`stock/fully-mgt/sale-manage/main` 每行含多达 22 个数值列（跨 `加购` → `销量` → `特定仓可用/预占用/不可用/已发货/待发` → `卖家仓实物库存` → `建议备货` → `可售天数`）。高发致命错读有两处：**① 把第 2 列 `用户累计加购数量` 误看成第 6 列 `近30天销量`；② 把第 13 列 `【卖家仓】仓内实物库存`（常为商家早期自填的数百上千虚拟库存）误看成第 7 列 Temu `仓内可用库存`**。写报告前务必通过 `parse_audit_json.py` 按精确列索引校验。
6. **新建后台标签 1.0s 渲染门禁与空安全取值**：调用 `Target.createTarget(..., background=True)` 后的前几百毫秒处于 `about:blank` 匿名源，**必须等待至少 1.0 秒**再附着或切入导航，页面脚本统一使用 `(document.body && document.body.innerText) || ''` 做空安全兜底，避免抓到 `google.com` 等错位标签或抛出 `TypeError`。
7. **热销款必须「库存 × 合规 × 转化」三维交叉验真**：只看销量榜会漏掉暗伤——例如部分热销款虽挂 `热销款` 或 `站外广告曝光中`，实则已是**仓内可用 0（纯 JIT 已断货）**且同时因 `EU Energy Label / CE-RoHS / EU DoC / Ecodesign` 上传失败被**欧盟 30+ 国及英/德/荷禁售**；另一些热销新品活动吃进数千访客却仅有 `0.02%` 支付转化。必须三表联查。
8. **紧盯五大高危倒计时与高倍惩戒**：每次体检必须显式扫描——① `settle/site-main` 履约账单欠费（随时停揽）；② `deliver-examine-board` 考核评级（C 级直接限制提现并取消揽收减免）及当前 **`JIT转备货发货率`**；③ 售后表 `3x–5x` 处理倍数 SKU（品质分常低于 45）；④ `recommended-retail-price`（收到通知 **2 天内**未确认自动套用参考价）；⑤ `newon/product-select` **`更新待确认` 倒计时**（常见于批量改标后待确认状态）以及 SKU 行内的 **`JIT X天后自动关JIT`**。
9. **同步扫描过期节日词、已作废 SKU 与说明书异常**：非主力在售品及未及时更新的老链接常残留过期季节词（如圣诞旺季还挂着 `Easter sale Easter gifts` / `Valentine's Day`），或因历史老规格 `已作废`、`改价 10 次` 拖累价格健康分，或因传错说明书 PDF 导致「处理失败」，需在 P1/P2 中单列清单。
10. **报告前置校验与简洁交付**：生成报告前检查 `list_tabs()` 确保无临时审计页残留；核对所有引用 URL、SPU/SKU、订单号、金额与百分数均源自当次实测快照。向用户回复时，直接给出可点击报告文件链接、最急 P0 止血项及下一步建议由用户拍板，**不在聊天中冗长复述报告全文**。

---

## 三、一键采集、解析与快速定位

### 1. 一键全后台只读采集 & 解析（标准流）

```bash
# Step 0: 先只读检查当前 Chrome 标签与会话（零修改）
python3 scripts/temu_store_audit.py --check-tabs

# Step 1: 指定目标店名与需要隔离的对照店名，全后台静默只读抓完 5 批次
python3 scripts/temu_store_audit.py \
  --shop "目标店铺名" \
  --exclude-shop "另一家同浏览器店铺名" \
  --out ./scratch/temu_audit_$(date +%Y%m%d) \
  --batches 1,2,3,4,5

# Step 2: 按 22 列严格契约解析快照、剔除串店与无权限页面，生成结构化验数底座
python3 scripts/parse_audit_json.py \
  --dir ./scratch/temu_audit_$(date +%Y%m%d) \
  --prefix diag \
  --md-out ./scratch/temu_audit_$(date +%Y%m%d)/parsed_summary.md \
  --json-out ./scratch/temu_audit_$(date +%Y%m%d)/parsed_summary.json
```

> 采集完成后再对照 [report-template.md](./references/report-template.md) 与 [metrics-rubric-and-pitfalls.md](./references/metrics-rubric-and-pitfalls.md) 的 P0/P1/P2 标准，补齐业务解读、Mermaid 因果图与 14 天行动方案，输出最终 Markdown 诊断报告。

### 2. 高频店铺症结 3 分钟定位树

```text
为什么收入排名倒数 / V5 垫底？
  ├─ 看首页「上新漏斗」：若 未发布/待寄样/价格申报中/待首单 合计 ≫ 在售数 → 商品丰富度 V5 主因（优先疏通「待创建首单」）
  ├─ 看「发货考核 + 资金限制 + 账单」：若 C 级/及时率<80%/虚假发货>0% + 账单欠费 → P0 限制提现/停揽危机
  ├─ 看「销售管理（按30日降序）× 合规（热销筛选）」：若主力 30d 销冠/潜力款「仓内可用=0」且欧盟/德荷资质失败 → 断货+禁售双杀
  ├─ 看「售后列表」：若出现品质分 40–50 且「处理倍数=5」→ 劣质/脆弱包装 SKU 正在 5 倍吞噬毛利与冻结售后款
  └─ 看「活动数据 + 流量成长 + RRP + 上新待确认」：若活动 CVR < 0.3%、单品 4000+ 访客 1 单、16+ 活动库存告急、RRP/标题倒计时待确认 → 流量浪费与价锚失守
```
