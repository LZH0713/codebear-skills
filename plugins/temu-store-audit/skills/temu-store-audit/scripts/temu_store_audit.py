#!/usr/bin/env python3
"""
Read-only, background-isolated Temu Seller Center multi-batch store auditor via `browser-harness`.

Safety guarantees:
1. 100% READ-ONLY: Never clicks confirm, pay, submit, delete, publish, appeal, or price-change controls.
2. Strictly background CDP: Always passes `background=True` to `Target.createTarget` and operates via
   `Target.attachToTarget(flatten=True)` + `session_id`; NEVER calls `activate=True`, `activate_tab`,
   `Target.activateTarget`, `Page.bringToFront`, or `osascript`.
3. Automatically detaches and closes any temporary target tab created during the audit via `atexit`.
4. Tags every captured page with `isTargetShop`, `isExcludedShop`, and `noPermission` to block cross-shop
   session contamination across `agentseller.temu.com`, `agentseller-us.temu.com`, and `seller.kuajingmaihuo.com`.

Usage:
  python3 temu_store_audit.py --check-tabs
  python3 temu_store_audit.py --shop "LANG YUN" --exclude-shop "HomeCarer" --out ./temu_audit_out
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List


def find_bh_binary() -> str:
    found = shutil.which("browser-harness")
    if found:
        return found
    fallback = Path.home() / ".local" / "bin" / "browser-harness"
    if fallback.is_file() and os.access(fallback, os.X_OK):
        return str(fallback)
    raise FileNotFoundError(
        "未找到 browser-harness 可执行文件，请确认已安装并在 PATH 或 ~/.local/bin/browser-harness 中。"
    )


def run_bh(script: str, env_vars: dict[str, str] | None = None, timeout: int = 240) -> str:
    bh = find_bh_binary()
    env = os.environ.copy()
    if env_vars:
        env.update(env_vars)
    res = subprocess.run(
        [bh],
        input=script,
        text=True,
        capture_output=True,
        env=env,
        timeout=timeout,
    )
    if res.returncode != 0:
        raise RuntimeError(f"browser-harness failed (rc={res.returncode}):\n{res.stderr or res.stdout}")
    return res.stdout


CHECK_TABS_SCRIPT = r"""
import json
tabs = list_tabs()
print("__BH_JSON__" + json.dumps(tabs, ensure_ascii=False))
"""


AUDIT_RUNNER_SCRIPT = r"""
import atexit, json, os, time

CFG = json.loads(os.environ["TEMU_AUDIT_CFG"])
TARGET_SHOP = CFG["shop"]
EXCLUDE_SHOPS = [s for s in CFG.get("exclude_shops", []) if s]
WAIT_SEC = float(CFG.get("wait", 4.5))
BATCHES = CFG["batches"]
OUT_DIR = CFG["out_dir"]

# Strictly background tab (NEVER omit background=True; NEVER activate/bringToFront)
tid = cdp("Target.createTarget", url="about:blank", background=True)["targetId"]
time.sleep(1.0)
sid = cdp("Target.attachToTarget", targetId=tid, flatten=True)["sessionId"]
cdp("Emulation.setFocusEmulationEnabled", enabled=True, session_id=sid)

def _cleanup():
    try:
        cdp("Target.detachFromTarget", sessionId=sid)
    except Exception:
        pass
    try:
        cdp("Target.closeTarget", targetId=tid)
    except Exception:
        pass

atexit.register(_cleanup)

EXTRACT_JS_TMPL = r'''
(() => {
  const txt = (document.body && document.body.innerText) ? document.body.innerText : '';
  const target = __TARGET_SHOP__;
  const excludes = __EXCLUDE_SHOPS__;
  const isTargetShop = target ? txt.includes(target) : true;
  const isExcludedShop = excludes.some(s => s && txt.includes(s));
  const noPermission = txt.includes('该区暂无权限') || txt.includes('暂无权限访问');
  const pagerEl = document.querySelector('.ant-pagination, [class*="pagination"], [class*="Pager"], [class*="pager"]');
  const pager = pagerEl ? (pagerEl.innerText || '').replace(/\s+/g, ' ').trim() : '';
  const rows = [];
  document.querySelectorAll('table tr, [role="row"]').forEach((tr) => {
    if (rows.length >= 150) return;
    const cells = [];
    tr.querySelectorAll('th, td, [role="gridcell"], [role="columnheader"]').forEach((c) => {
      cells.push((c.innerText || '').replace(/\s+/g, ' ').trim());
    });
    const joined = cells.join(' ');
    if (joined && !joined.startsWith('商品信息 SKU名称')) {
      rows.push(cells);
    }
  });
  return {
    url: location.href,
    title: document.title || '',
    isTargetShop,
    isExcludedShop,
    noPermission,
    pager,
    row_count: rows.length,
    rows,
    text: txt.slice(0, 16000)
  };
})()
'''

EXTRACT_JS = (
    EXTRACT_JS_TMPL
    .replace("__TARGET_SHOP__", json.dumps(TARGET_SHOP, ensure_ascii=False))
    .replace("__EXCLUDE_SHOPS__", json.dumps(EXCLUDE_SHOPS, ensure_ascii=False))
)

NAV_LINKS_JS = r'''
(() => {
  const out = [];
  document.querySelectorAll('a[href]').forEach((a) => {
    const t = (a.innerText || '').replace(/\s+/g, ' ').trim();
    const h = a.href || '';
    if (t && h) out.push({t, h});
  });
  return out.slice(0, 200);
})()
'''

def ev(expr):
    res = cdp("Runtime.evaluate", expression=expr, returnByValue=True, session_id=sid)
    return (res.get("result") or {}).get("value")

def visit(url, wait_s=None, click_js=None, extra_wait=3.0):
    cdp("Page.navigate", url=url, session_id=sid)
    time.sleep(wait_s if wait_s is not None else WAIT_SEC)
    if click_js:
        ev(click_js)
        time.sleep(extra_wait)
    return ev(EXTRACT_JS) or {"url": url, "error": "empty_eval"}

BATCH_DEFS = {
    "1": ("diag_01_home.json", [
        ("site_main", "https://seller.kuajingmaihuo.com/settle/site-main", None, None),
        ("home", "https://agentseller.temu.com/", None, None),
    ]),
    "2": ("diag_02_compliance.json", [
        ("govern_dashboard", "https://agentseller.temu.com/govern/dashboard", None, None),
        ("upload_qual_best", "https://agentseller.temu.com/govern/upload-qualifications?uploadStatusList=1,3&goodsStatusList=0,1&isBestSelling=true", None, None),
        ("live_photos_onsale", "https://agentseller.temu.com/govern/compliant-live-photos?checkTypeStatusList=1,4,7&goodsStatusList=1,2", None, None),
        ("info_supp_best", "https://agentseller.temu.com/govern/information-supplementation?taskStatusList=2,5&goodsStatusList=1,2&isBestSelling=true", None, None),
        ("cat_correct", "https://agentseller.temu.com/govern/goods-category-correct?status=0", None, None),
        ("qe_punishment", "https://agentseller.temu.com/govern-platform/punishment/qe-punishment", None, None),
        ("mall_appeal", "https://agentseller.temu.com/mmsos/mall-appeal.html", None, None),
        ("fund_limited", "https://agentseller.temu.com/labor/limited/list", None, None),
        ("performance_info", "https://agentseller.temu.com/main/performance-info", None, None),
        ("error_message", "https://agentseller.temu.com/main/error-message", None, None),
    ]),
    "3": ("diag_03_fulfillment.json", [
        ("deliver_examine", "https://agentseller.temu.com/wms/deliver-examine-board", None, None),
        ("sale_manage_p1", "https://agentseller.temu.com/stock/fully-mgt/sale-manage/main", None, None),
        ("sale_out_board", "https://agentseller.temu.com/stock/fully-mgt/sale-manage/board/sku-sale-out", None, None),
    ]),
    "4": ("diag_04_traffic_quality.json", [
        ("aftersales_info", "https://agentseller.temu.com/main/aftersales/information", None, None),
        ("evaluate_list", "https://agentseller.temu.com/main/evaluate/evaluate-list", None, None),
        ("evaluate_summary", "https://agentseller.temu.com/main/evaluate/evaluate-summary", None, None),
        ("flux_analysis_us", "https://agentseller-us.temu.com/main/flux-analysis", None, None),
        ("flux_analysis_glo", "https://agentseller.temu.com/main/flux-analysis", None, None),
        ("goods_data", "https://agentseller.temu.com/main/data-center/goods-data", None, None),
        ("hot_sale_rank", "https://agentseller.temu.com/main/hot-sale-rank", None, None),
        ("qc_detail", "https://seller.kuajingmaihuo.com/wms/qc-detail", None, None),
        ("goods_list_onsale_check", "https://agentseller.temu.com/goods/list", None, None),
    ]),
    "5": ("diag_05_pricing_mkt.json", [
        ("newon_select", "https://agentseller.temu.com/newon/product-select", None, None),
        ("compete_manager", "https://agentseller.temu.com/newon/compete-manager", None, None),
        ("rrp_center", "https://agentseller.temu.com/goods/recommended-retail-price", None, None),
        ("flow_grow", "https://agentseller.temu.com/main/flow-grow", None, None),
        ("act_data_full", "https://agentseller.temu.com/main/act/data-full", None, None),
        ("marketing_activity", "https://agentseller.temu.com/activity/marketing-activity", None, None),
        ("marketing_tools", "https://agentseller.temu.com/activity/marketing-tools", None, None),
        ("retrieval_board", "https://agentseller.temu.com/goods/retrieval-board", None, None),
        ("labor_settle", "https://agentseller.temu.com/labor/settle", None, None),
        ("sale_manage_sorted_30d", "https://agentseller.temu.com/stock/fully-mgt/sale-manage/main", r'''
          (() => {
            const headers = [...document.querySelectorAll('th, [role="columnheader"]')];
            const h = headers.find(el => (el.innerText || '').includes('近30天'));
            if (h) {
              const icon = h.querySelector('[class*="sort"], [class*="desc"], svg, span');
              (icon || h).click();
              return 'clicked_30d';
            }
            return 'not_found';
          })()
        ''', 4.0),
        ("ads_temu", "https://ads.temu.com/index.html?adAreaOverride=2&source=2&seller_source=11", None, None),
    ]),
}

os.makedirs(OUT_DIR, exist_ok=True)
written = []
for b in BATCHES:
    if b not in BATCH_DEFS:
        continue
    fname, specs = BATCH_DEFS[b]
    data = {}
    for key, url, click_js, extra_w in specs:
        data[key] = visit(url, wait_s=None, click_js=click_js, extra_wait=extra_w or 3.0)
        if b == "1" and key == "home":
            data["nav_links"] = ev(NAV_LINKS_JS) or []
    out_path = os.path.join(OUT_DIR, fname)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    written.append(out_path)

print("__BH_JSON__" + json.dumps({"written": written}, ensure_ascii=False))
"""


def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Read-only background Temu Seller Center store audit collector (via browser-harness)."
    )
    ap.add_argument("--shop", default="", help="Target shop name displayed in Seller Center (e.g. 'LANG YUN').")
    ap.add_argument(
        "--exclude-shop",
        default="",
        help="Comma-separated shop names to treat as cross-shop leaks if encountered (e.g. 'HomeCarer').",
    )
    ap.add_argument("--out", default="./temu_audit_out", help="Directory to write diag_01..05 JSON snapshots.")
    ap.add_argument("--batches", default="1,2,3,4,5", help="Comma-separated batches to run (1..5).")
    ap.add_argument("--wait", type=float, default=4.5, help="Seconds to wait after each Page.navigate (default 4.5).")
    ap.add_argument("--check-tabs", action="store_true", help="Read-only check of currently open Chrome tabs; exits 0.")
    return ap.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    args = parse_args(argv)
    if args.check_tabs:
        out = run_bh(CHECK_TABS_SCRIPT, timeout=30)
        marker = "__BH_JSON__"
        idx = out.rfind(marker)
        if idx == -1:
            print(out)
            return 0
        tabs = json.loads(out[idx + len(marker) :].strip())
        print(f"Open Chrome tabs ({len(tabs)}):")
        for t in tabs:
            print(f"  {t.get('targetId')} | active={t.get('active')} | {t.get('title')} | {t.get('url')}")
        return 0

    if not args.shop.strip():
        print("Error: --shop is required unless --check-tabs is set.", file=sys.stderr)
        return 2

    cfg = {
        "shop": args.shop.strip(),
        "exclude_shops": [s.strip() for s in args.exclude_shop.split(",") if s.strip()],
        "out_dir": os.path.abspath(args.out),
        "batches": [b.strip() for b in args.batches.split(",") if b.strip()],
        "wait": args.wait,
    }
    out = run_bh(AUDIT_RUNNER_SCRIPT, env_vars={"TEMU_AUDIT_CFG": json.dumps(cfg, ensure_ascii=False)}, timeout=420)
    marker = "__BH_JSON__"
    idx = out.rfind(marker)
    if idx != -1:
        res = json.loads(out[idx + len(marker) :].strip())
        for p in res.get("written", []):
            print(f"Saved: {p}")
    else:
        print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
