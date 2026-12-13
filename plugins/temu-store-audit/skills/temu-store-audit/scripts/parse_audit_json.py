#!/usr/bin/env python3
"""
Strict schema-aware parser for Temu Seller Center audit snapshots (`diag_01..05.json` or `langyun_diag_01..05.json`).

Enforces:
1. Cross-shop filtering (`isTargetShop == False` or `isExcludedShop == True` or `isLangYun == False` / `isHomeCarer == True`).
2. Permission boundary reporting (`该区暂无权限`).
3. Exact `sale_manage` 22-column anchored extraction (anchoring on `已生效`/`已作废`/`已失效` status cell + SPU `合计` rows),
   preventing misreads between `用户累计加购数量` vs `近30天销量` and `【卖家仓】仓内实物库存` vs `仓内可用库存`.

Usage:
  python3 parse_audit_json.py --dir /path/to/scratch --prefix diag
  python3 parse_audit_json.py --dir /path/to/scratch --prefix langyun_diag --md-out summary.md --json-out summary.json
"""
from __future__ import annotations

import argparse
import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple


STATUS_TOKENS = {"已生效", "已作废", "已失效"}


def _clean(s: Any) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip()


def _parse_int(s: Any) -> Optional[int]:
    t = _clean(s).replace(",", "")
    if not t or t == "-":
        return None
    m = re.match(r"^(-?\d+)", t)
    return int(m.group(1)) if m else None


def _parse_float(s: Any) -> Optional[float]:
    t = _clean(s).replace(",", "").replace("￥", "").replace("¥", "")
    m = re.search(r"(-?\d+(?:\.\d+)?)", t)
    return float(m.group(1)) if m else None


def _get_text(page: Dict[str, Any]) -> str:
    for k in ("text", "body_full", "tx"):
        if isinstance(page.get(k), str):
            return page[k]
    return ""


def _classify_page(key: str, page: Dict[str, Any]) -> str:
    """Return 'ok', 'excluded_cross_shop', 'ads_login', 'no_permission', or 'non_page'."""
    if not isinstance(page, dict) or not page.get("url"):
        return "non_page"
    url = page.get("url", "")
    txt = _get_text(page)
    if "ads.temu.com/login" in url:
        return "ads_login"
    # New schema
    if "isTargetShop" in page:
        if page.get("isExcludedShop") or not page.get("isTargetShop"):
            return "excluded_cross_shop"
        if page.get("noPermission") or "该区暂无权限" in txt:
            return "no_permission"
        return "ok"
    # Legacy langyun_diag schema compatibility
    if page.get("isHomeCarer") is True or page.get("isLangYun") is False:
        return "excluded_cross_shop"
    if "该区暂无权限" in txt:
        return "no_permission"
    return "ok"


def parse_home_and_bill(d1: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    sm = d1.get("site_main") or {}
    sm_txt = _get_text(sm)
    m_bill = re.search(r"总待缴费金额\(CNY\)[^\d]*([\d,.]+)", sm_txt)
    if m_bill:
        out["pending_bill_cny"] = float(m_bill.group(1).replace(",", ""))
    out["pending_bill_warning"] = "暂停提供服务" in sm_txt or "上门揽收" in sm_txt

    home = d1.get("home") or {}
    htxt = _get_text(home)
    patterns = {
        "on_sale_count": r"在售商品数\s*(\d+)",
        "today_sales": r"今日销量\s*(\d+)",
        "sales_7d": r"近7日销量\s*(\d+)",
        "traffic_goods": r"商品流量情况\s*(\d+)",
        "almost_sold_out": r"即将售罄\s*(\d+)",
        "suggested_restock": r"建议备货\s*(\d+)",
        "info_to_modify": r"商品信息待修改\s*(\d+)",
        "open_price_to_confirm": r"开款价格待确认\s*(\d+)",
        "price_adj_to_confirm": r"调价待确认\s*(\d+)",
        "jit_24h_rate": r"JIT 24h发货率\s*([\d.]+%)",
        "jit_to_stock_rate": r"JIT转备货发货率\s*([\d.]+%)",
        "funnel_unpublished": r"未发布\s*(\d+)",
        "funnel_sample_pending": r"待寄样\s*(\d+)",
        "funnel_reviewing": r"审版中\s*(\d+)",
        "funnel_price_applying": r"价格申报中\s*(\d+)",
        "funnel_wait_first_order": r"待创建首单\s*(\d+)",
        "funnel_first_order_created": r"已创建首单\s*(\d+)",
        "funnel_published": r"已发布到站点\s*(\d+)",
        "funnel_removed": r"已下架/终止\s*(\d+)",
        "inflow_7d_cny": r"近7日账户流入总金额（CNY\)\s*[¥￥]?\s*([\d,.]+)",
        "income_tier_rank": r"本店收入层级排名([^\n，,]+)",
    }
    for k, pat in patterns.items():
        m = re.search(pat, htxt)
        if m:
            val = m.group(1).strip()
            if k in {
                "on_sale_count",
                "today_sales",
                "sales_7d",
                "traffic_goods",
                "almost_sold_out",
                "suggested_restock",
                "info_to_modify",
                "open_price_to_confirm",
                "price_adj_to_confirm",
                "funnel_unpublished",
                "funnel_sample_pending",
                "funnel_reviewing",
                "funnel_price_applying",
                "funnel_wait_first_order",
                "funnel_first_order_created",
                "funnel_published",
                "funnel_removed",
            }:
                out[k] = int(val)
            elif k == "inflow_7d_cny":
                out[k] = float(val.replace(",", ""))
            else:
                out[k] = val

    factors = {}
    for fname in ["店铺流量层级", "申报金额健康分数层级", "商品丰富度层级", "售罄指标层级"]:
        mf = re.search(rf"{fname}\s*(V\d+)\s*([^\n]*)", htxt)
        if mf:
            factors[fname] = f"{mf.group(1)} ({mf.group(2).strip()})"
    out["tier_factors"] = factors
    return out


def parse_compliance_and_funds(d2: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    fl = d2.get("fund_limited") or {}
    items = []
    total = 0.0
    for r in fl.get("rows", []):
        if isinstance(r, list) and len(r) >= 2 and ("￥" in r[1] or "¥" in r[1]):
            amt = _parse_float(r[1])
            if amt is not None:
                items.append({"reason": _clean(r[0]), "amount_cny": round(amt, 2)})
                total += amt
    out["fund_limited_items"] = items
    out["fund_limited_total_cny"] = round(total, 2)

    gd_txt = _get_text(d2.get("govern_dashboard") or {})
    m_gpsr_info = re.search(r"(\d+)个不符合GPSR法规.*?影响欧盟", gd_txt)
    if m_gpsr_info:
        out["govern_gpsr_info_count"] = int(m_gpsr_info.group(1))

    ma_txt = _get_text(d2.get("mall_appeal") or {})
    m_fine = re.search(r"(\d{15,})\s+([^\n]+?)\s+-\s+\d+\s+([\d.]+ CNY)", ma_txt)
    if m_fine:
        out["mall_appeal_sample"] = {
            "id": m_fine.group(1),
            "reason": m_fine.group(2).strip(),
            "fine": m_fine.group(3),
        }
    return out


def parse_deliver_examine(d3: Dict[str, Any]) -> Dict[str, Any]:
    de = d3.get("deliver_examine") or {}
    txt = _get_text(de)
    out: Dict[str, Any] = {}
    m_per = re.search(r"评估周期\s*([^\n]+)\s*(\d{4}-\d{2}-\d{2}\s*~\s*\d{4}-\d{2}-\d{2})", txt)
    if m_per:
        out["period"] = f"{m_per.group(1).strip()} ({m_per.group(2).strip()})"
    if "因您为C级商家，已被采取限制提现措施" in txt:
        out["grade"] = "较差(C)"
        out["withdrawal_restricted"] = True
    m_timely = re.search(r"发货及时率\s*([\d.]+%)", txt)
    if m_timely:
        out["timely_rate"] = m_timely.group(1)
    m_fake = re.search(r"虚假发货率\s*([\d.]+%)", txt)
    if m_fake:
        out["fake_ship_rate"] = m_fake.group(1)
    out["wb_orders"] = sorted(set(re.findall(r"WB\d{10,}", txt)))
    out["skc_involved"] = sorted(set(re.findall(r"SKC[：:]\s*(\d+)", txt)))
    return out


def parse_sale_manage(pages: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Parse stock/fully-mgt/sale-manage/main using BOTH SPU `合计` rows and anchored SKU status offsets.
    """
    spus: Dict[str, Dict[str, Any]] = {}
    for page in pages:
        if not isinstance(page, dict):
            continue
        current_spu: Optional[str] = None
        for r in page.get("rows", []):
            if not isinstance(r, list) or not r:
                continue
            cells = [_clean(c) for c in r]
            if cells[0] == "合计":
                if current_spu and current_spu in spus and len(cells) >= 15:
                    # 合计 | - | - | 缺货(3) | 7d加(4) | 累加(5) | 订阅(6) | 今日(7) | 7d销(8) | 30d销(9) | 仓内可用(10) | 预占用(11) | 暂不可用(12) | 已发货(13) | 待发(14) | 待审(15)
                    spus[current_spu]["sum_row"] = {
                        "shortage": _parse_int(cells[3]),
                        "cart_7d": _parse_int(cells[4]),
                        "cart_total": _parse_int(cells[5]),
                        "today_sales": _parse_int(cells[7]),
                        "sales_7d": _parse_int(cells[8]),
                        "sales_30d": _parse_int(cells[9]),
                        "wh_avail": _parse_int(cells[10]),
                        "wh_preoccupied": _parse_int(cells[11]),
                        "wh_unavail": _parse_int(cells[12]),
                        "in_transit": _parse_int(cells[13]),
                        "pending_ship": _parse_int(cells[14]),
                    }
                continue

            # Skip 海外仓组 sub-rows (len ~ 16) without corrupting current_spu metrics
            if "海外仓组" in cells[0] and len(cells) < 22:
                continue

            # Check if row contains an SPU declaration
            joined_head = " ".join(cells[:3])
            m_spu = re.search(r"SPU[：:]\s*(\d+)", joined_head)
            if m_spu:
                current_spu = m_spu.group(1)
                spu_entry = spus.setdefault(
                    current_spu,
                    {
                        "spu": current_spu,
                        "skc": (re.search(r"SKC[：:]\s*(\d+)", joined_head).group(1) if re.search(r"SKC[：:]\s*(\d+)", joined_head) else ""),
                        "title": cells[1].split(" SKC：")[0][:120] if len(cells) > 1 else joined_head[:120],
                        "rating": (re.search(r"(\d\.\d分)", joined_head).group(1) if re.search(r"(\d\.\d分)", joined_head) else "暂无"),
                        "reviews": (_parse_int(re.search(r"评论数[:：]\s*(\d+)", joined_head).group(1)) if re.search(r"评论数[:：]\s*(\d+)", joined_head) else 0),
                        "quality_score": (re.search(r"品质分[：:]\s*([^\s]+)", joined_head).group(1) if re.search(r"品质分[：:]\s*([^\s]+)", joined_head) else "暂无"),
                        "flags": [
                            f
                            for f in ["热销款", "已缺货", "已断货", "即将断码", "站外广告曝光中", "美国销售潜力品", "建议备货"]
                            if f in joined_head
                        ],
                        "skus": {},
                        "sum_row": None,
                    },
                )

            if not current_spu or current_spu not in spus:
                continue

            # Anchor status column (`已生效` / `已作废` / `已失效`)
            status_idx = next((idx for idx, c in enumerate(cells[:8]) if c in STATUS_TOKENS), None)
            if status_idx is None or len(cells) < status_idx + 14:
                continue

            sku_cell = cells[status_idx - 2] if status_idx >= 2 else cells[0]
            m_sku = re.search(r"SKU ID[：:]\s*(\d+)", sku_cell)
            if not m_sku:
                continue
            sku_id = m_sku.group(1)
            offs = cells[status_idx + 1 :]
            seller_wh = _parse_int(offs[13]) if len(offs) > 13 else None
            sug_restock = _parse_int(offs[18]) if len(offs) > 18 else None
            wh_dos = _parse_float(offs[20]) if len(offs) > 20 else None
            jit_auto_close = None
            m_jit = re.search(r"(JIT[^\s|]*自动关JIT)", sku_cell)
            if m_jit:
                jit_auto_close = m_jit.group(1)

            spus[current_spu]["skus"][sku_id] = {
                "sku_id": sku_id,
                "status": cells[status_idx],
                "jit_auto_close": jit_auto_close,
                "cart_7d": _parse_int(offs[1]) if len(offs) > 1 else None,
                "cart_total": _parse_int(offs[2]) if len(offs) > 2 else None,
                "sales_7d": _parse_int(offs[5]) if len(offs) > 5 else None,
                "sales_30d": _parse_int(offs[6]) if len(offs) > 6 else None,
                "wh_avail": _parse_int(offs[7]) if len(offs) > 7 else None,
                "in_transit": _parse_int(offs[10]) if len(offs) > 10 else None,
                "pending_ship": _parse_int(offs[11]) if len(offs) > 11 else None,
                "seller_wh": seller_wh,
                "suggested_restock": sug_restock,
                "wh_dos": wh_dos,
            }

    # Aggregate clean per-SPU view prioritizing `sum_row`, else summing active SKU rows
    summarized = []
    for spu_id, info in spus.items():
        sr = info.get("sum_row")
        active_skus = [s for s in info["skus"].values() if s["status"] == "已生效"]
        if sr:
            s7, s30, wh, c7, ct = sr["sales_7d"], sr["sales_30d"], sr["wh_avail"], sr["cart_7d"], sr["cart_total"]
        else:
            s7 = sum((s["sales_7d"] or 0) for s in active_skus)
            s30 = sum((s["sales_30d"] or 0) for s in active_skus)
            wh = sum((s["wh_avail"] or 0) for s in active_skus)
            c7 = sum((s["cart_7d"] or 0) for s in active_skus)
            ct = sum((s["cart_total"] or 0) for s in active_skus)
        sug_total = sum((s["suggested_restock"] or 0) for s in active_skus if s["suggested_restock"])
        min_dos_vals = [s["wh_dos"] for s in active_skus if s["wh_dos"] is not None]
        jit_alerts = [s["jit_auto_close"] for s in active_skus if s.get("jit_auto_close")]
        void_count = sum(1 for s in info["skus"].values() if s["status"] != "已生效")
        summarized.append(
            {
                "spu": spu_id,
                "skc": info["skc"],
                "title": info["title"],
                "rating": info["rating"],
                "reviews": info["reviews"],
                "quality_score": info["quality_score"],
                "sales_7d": s7,
                "sales_30d": s30,
                "cart_7d": c7,
                "cart_total": ct,
                "wh_avail": wh,
                "suggested_restock": sug_total,
                "min_wh_dos": min(min_dos_vals) if min_dos_vals else None,
                "void_sku_count": void_count,
                "jit_alerts": jit_alerts,
                "flags": info["flags"],
            }
        )
    summarized.sort(key=lambda x: ((x["sales_30d"] or 0), (x["cart_total"] or 0)), reverse=True)
    return {"total_spus_parsed": len(summarized), "spus": summarized}


def parse_aftersales_newon_act_rrp(d4: Dict[str, Any], d5: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    af = d4.get("aftersales_info") or {}
    m_af = re.search(r"共有\s*(\d+)\s*条", af.get("pager", ""))
    if m_af:
        out["aftersales_total_records"] = int(m_af.group(1))
    penalties: Dict[str, Dict[str, Any]] = {}
    for r in af.get("rows", []):
        if isinstance(r, list) and len(r) >= 7:
            sku = _clean(r[2])
            qscore = _parse_float(r[4])
            mult = _parse_int(r[5])
            reason = _clean(r[6])
            if (mult is not None and mult >= 3) or (qscore is not None and qscore < 50):
                penalties[sku] = {"sku": sku, "quality_score": qscore, "multiplier": mult, "reason": reason}
    out["high_penalty_aftersales_skus"] = list(penalties.values())

    gl = d4.get("goods_list_onsale_check") or {}
    gl_txt = _clean(_get_text(gl))
    m_tabs = re.search(r"全部\s*(\d+)\s*在售中\s*(\d+)\s*未发布到站点\s*(\d+)\s*已下架/已终止\s*(\d+)", gl_txt)
    if m_tabs:
        out["goods_list_counts"] = {
            "all": int(m_tabs.group(1)),
            "on_sale": int(m_tabs.group(2)),
            "unpublished": int(m_tabs.group(3)),
            "removed": int(m_tabs.group(4)),
        }

    ns = d5.get("newon_select") or {}
    ns_txt = _get_text(ns)
    out["newon_counts"] = {
        k: int(m.group(1))
        for k, pat in [
            ("info_to_confirm", r"商品信息待确认\s*(\d+)"),
            ("to_modify", r"待修改\s*(\d+)"),
            ("sample_pending", r"待寄样\s*(\d+)"),
            ("price_to_confirm", r"价格待确认\s*(\d+)"),
            ("flow_to_grow", r"流量待增长\s*(\d+)"),
        ]
        if (m := re.search(pat, ns_txt))
    }
    ns_items = []
    for r in ns.get("rows", []):
        rs = _clean(" ".join(r) if isinstance(r, list) else r)
        m_spu = re.search(r"SPU[：:]\s*(\d+)", rs)
        if m_spu:
            flags = [f for f in ["违规待整改", "更新待确认", "上新待确认", "商品流量近期有下降", "已作废"] if f in rs]
            ns_items.append({"spu": m_spu.group(1), "flags": flags})
    out["newon_parsed_items"] = ns_items

    act_txt = _get_text(d5.get("act_data_full") or {})
    m_act = re.search(
        r"活动商品数\s*(\d+).*?活动成交额\(CNY\)\s*([\d,.]+).*?活动销量\s*(\d+).*?活动商品访客数\s*(\d+).*?访客点击转化率\s*([\d.]+%).*?访客支付转化率\s*([\d.]+%)",
        _clean(act_txt),
    )
    if m_act:
        out["activity_7d"] = {
            "goods_count": int(m_act.group(1)),
            "gmv_cny": float(m_act.group(2).replace(",", "")),
            "orders": int(m_act.group(3)),
            "visitors": int(m_act.group(4)),
            "ctr": m_act.group(5),
            "cvr": m_act.group(6),
        }

    rrp_txt = _get_text(d5.get("rrp_center") or {})
    out["rrp_counts"] = {
        k: int(m.group(1))
        for k, pat in [
            ("to_fill", r"待填写\s*(\d+)"),
            ("to_modify", r"待修改\s*(\d+)"),
            ("to_confirm", r"待确认\s*(\d+)"),
            ("submitted", r"已提交\s*(\d+)"),
        ]
        if (m := re.search(pat, rrp_txt))
    }
    return out


def render_markdown(summary: Dict[str, Any]) -> str:
    hb = summary["home_and_bill"]
    cf = summary["compliance_and_funds"]
    de = summary["deliver_examine"]
    sm = summary["sale_manage"]
    extra = summary["aftersales_newon_act_rrp"]
    b = summary["boundaries"]

    lines = [
        "# Temu 店铺自动化体检数据底座（精确对齐验证输出）",
        "",
        "## 1. 会话隔离与权限边界",
        f"- **已剔除跨店页面**：{', '.join(b['excluded_cross_shop']) if b['excluded_cross_shop'] else '无'}",
        f"- **权限受限页面（该区暂无权限）**：{', '.join(b['no_permission']) if b['no_permission'] else '无'}",
        f"- **广告后台状态**：{', '.join(b['ads_login']) if b['ads_login'] else '正常或未抓'}",
        "",
        "## 2. 店铺大盘、欠费、C 级考核与资金限制",
        f"- **履约账单待缴**：`¥{hb.get('pending_bill_cny', 0):.2f}`（停揽警示={hb.get('pending_bill_warning')}）",
        f"- **在售 / 今日 / 近7日销量**：`{hb.get('on_sale_count')}` / `{hb.get('today_sales')}` / `{hb.get('sales_7d')}` | **JIT 转备货发货率**：`{hb.get('jit_to_stock_rate')}` | **JIT 24h**：`{hb.get('jit_24h_rate')}`",
        f"- **上新漏斗**：未发布 `{hb.get('funnel_unpublished')}` / 待寄样 `{hb.get('funnel_sample_pending')}` / 审版中 `{hb.get('funnel_reviewing')}` / 价格申报中 `{hb.get('funnel_price_applying')}` / 待创建首单 `{hb.get('funnel_wait_first_order')}` / 已发布 `{hb.get('funnel_published')}` / 下架 `{hb.get('funnel_removed')}`",
        f"- **近7日账户流入**：`¥{hb.get('inflow_7d_cny', 0):,.2f}` | **收入层级排名**：`{hb.get('income_tier_rank')}` | **四因子**：`{json.dumps(hb.get('tier_factors'), ensure_ascii=False)}`",
        f"- **发货考核**：`{de.get('period')}` | 评级 `{de.get('grade')}` | 限制提现=`{de.get('withdrawal_restricted')}` | 及时率 `{de.get('timely_rate')}` | 虚假发货率 `{de.get('fake_ship_rate')}` | 涉及单 `{de.get('wb_orders')}`",
        f"- **资金限制总额**：`¥{cf.get('fund_limited_total_cny', 0):,.2f}`（共 `{len(cf.get('fund_limited_items', []))}` 项）",
        f"- **售后记录数**：`{extra.get('aftersales_total_records')}` | **高倍赔付 SKU**：`{len(extra.get('high_penalty_aftersales_skus', []))}` 个 | **RRP**：`{extra.get('rrp_counts')}` | **活动7日**：`{extra.get('activity_7d')}`",
        "",
        f"## 3. 销售管理精确对齐结果（共解析 `{sm['total_spus_parsed']}` 个 SPU，按近 30 日销量降序）",
        "",
        "| SPU ID | 近7日销量 | 近30天销量 | 7日加购 | 累计加购 | 仓内可用库存 | 最小仓内可售天 | 建议备货 | 品质分 / 评分 |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |",
    ]
    for row in sm["spus"][:15]:
        lines.append(
            f"| `{row['spu']}` | {row['sales_7d']} | {row['sales_30d']} | {row['cart_7d']} | {row['cart_total']} | {row['wh_avail']} | {row['min_wh_dos']} | {row['suggested_restock']} | {row['quality_score']} / {row['rating']} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Parse Temu Store Audit JSON snapshots into verified structured data.")
    ap.add_argument("--dir", required=True, help="Directory containing *_01_home.json .. *_05_pricing_mkt.json.")
    ap.add_argument("--prefix", default="diag", help="Filename prefix (default 'diag'; e.g. 'langyun_diag').")
    ap.add_argument("--md-out", default="", help="Optional path to write Markdown summary.")
    ap.add_argument("--json-out", default="", help="Optional path to write parsed JSON summary.")
    args = ap.parse_args(argv)

    suffixes = {
        "d1": f"{args.prefix}_01_home.json",
        "d2": f"{args.prefix}_02_compliance.json",
        "d3": f"{args.prefix}_03_fulfillment.json",
        "d4": f"{args.prefix}_04_traffic_quality.json",
        "d5": f"{args.prefix}_05_pricing_mkt.json",
    }
    loaded: Dict[str, Dict[str, Any]] = {}
    for k, fn in suffixes.items():
        p = os.path.join(args.dir, fn)
        loaded[k] = json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else {}

    boundaries: Dict[str, List[str]] = {"excluded_cross_shop": [], "no_permission": [], "ads_login": []}
    for bname, data in loaded.items():
        for key, page in data.items():
            if isinstance(page, dict):
                cls = _classify_page(key, page)
                if cls == "excluded_cross_shop":
                    boundaries["excluded_cross_shop"].append(f"{bname}.{key} ({page.get('url')})")
                elif cls == "no_permission":
                    boundaries["no_permission"].append(f"{bname}.{key} ({page.get('url')})")
                elif cls == "ads_login":
                    boundaries["ads_login"].append(f"{bname}.{key} -> login required")

    sale_pages = [
        p
        for p in [
            loaded["d5"].get("sale_manage_sorted_30d"),
            loaded["d5"].get("sale_manage_sorted_30d_b"),
            loaded["d5"].get("sale_manage_sorted_30d_a"),
            loaded["d3"].get("sale_manage_p1"),
            loaded["d3"].get("sale_manage_p2"),
        ]
        if isinstance(p, dict)
    ]

    summary = {
        "boundaries": boundaries,
        "home_and_bill": parse_home_and_bill(loaded["d1"]),
        "compliance_and_funds": parse_compliance_and_funds(loaded["d2"]),
        "deliver_examine": parse_deliver_examine(loaded["d3"]),
        "sale_manage": parse_sale_manage(sale_pages),
        "aftersales_newon_act_rrp": parse_aftersales_newon_act_rrp(loaded["d4"], loaded["d5"]),
    }

    md = render_markdown(summary)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
    if args.md_out:
        with open(args.md_out, "w", encoding="utf-8") as f:
            f.write(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
