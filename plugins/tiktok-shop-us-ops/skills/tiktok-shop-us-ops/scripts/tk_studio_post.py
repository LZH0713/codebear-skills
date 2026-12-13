#!/usr/bin/env python3
"""
Reusable background-isolated TikTok Studio Shoppable Video Publisher via `browser-harness`.
- Uses isolated CDP `Target.createTarget(..., background=True)` + `Target.attachToTarget(flatten=True)`
  + `Emulation.setFocusEmulationEnabled(True)` so it NEVER switches tabs or steals window focus.
- Enforces US preflight region & timezone gate before uploading.
- Verifies DraftJS editor clears to 0/4000 and updates cleanly with exact caption (no filename leak).
- Attaches the target TikTok Shop product ID and renames the Orange Cart badge to <=30 clean chars.

Usage:
  python3 tk_studio_post.py \
    --video /abs/path/to/clean_9x16.mp4 \
    --caption "Your compliant caption #booknook ..." \
    --product-id 1732935186038296715 \
    --cart-label "Christmas Music Box Book Nook" \
    [--probe-url "https://www.tiktok.com/@yourhandle"] \
    [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

RUNNER_CODE = r"""
import atexit, json, os, re, time

CFG = json.loads(os.environ["TK_POST_CFG"])

created_tid = None
tabs = list_tabs()
tk_tab = next((t for t in tabs if "tiktok.com/tiktokstudio" in (t.get("url") or "")), None)
if not tk_tab:
    try:
        tid = cdp("Target.createTarget", url="https://www.tiktok.com/tiktokstudio/upload", background=True)["targetId"]
    except Exception:
        tid = cdp("Target.createTarget", url="https://www.tiktok.com/tiktokstudio/upload")["targetId"]
    created_tid = tid
    time.sleep(3.5)
else:
    tid = tk_tab["targetId"]

sid = cdp("Target.attachToTarget", targetId=tid, flatten=True)["sessionId"]

def _cleanup():
    try:
        cdp("Target.detachFromTarget", sessionId=sid)
    except Exception:
        pass
    if created_tid:
        try:
            cdp("Target.closeTarget", targetId=created_tid)
        except Exception:
            pass

atexit.register(_cleanup)
cdp("Emulation.setFocusEmulationEnabled", session_id=sid, enabled=True)
cdp("Emulation.setTimezoneOverride", session_id=sid, timezoneId="America/Los_Angeles")
try:
    cdp("Emulation.setLocaleOverride", session_id=sid, locale="en-US")
except Exception as e:
    print("LOCALE_OVERRIDE_NOTE:", e)
cdp("Emulation.setGeolocationOverride", session_id=sid, latitude=34.0522, longitude=-118.2437, accuracy=100)

def eval_js(expr):
    r = cdp("Runtime.evaluate", session_id=sid, expression=expr, returnByValue=True, awaitPromise=True)
    return r.get("result", {}).get("value")

def get_counter():
    m = re.search(r"(\d+)/4000", eval_js("document.body.innerText") or "")
    return int(m.group(1)) if m else -1

cdp("Page.navigate", session_id=sid, url="https://www.tiktok.com/tiktokstudio/upload")
time.sleep(3.5)

probe_urls = ["https://www.tiktok.com/"]
if CFG.get("probe_url"):
    probe_urls.append(CFG["probe_url"])
probe_urls_js = json.dumps(probe_urls)

us_probe = eval_js(f'''(async () => {{
  const urls = {probe_urls_js};
  let lastErr = null;
  for (const u of urls) {{
    try {{
      const r = await fetch(u, {{credentials: "omit", cache: "no-store"}});
      const h = await r.text();
      const m = h.match(/<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)<\\/script>/s);
      if (!m) continue;
      const c = (JSON.parse(m[1]).__DEFAULT_SCOPE__ || {{}})["webapp.app-context"] || {{}};
      if (c.region) {{
        return {{region: c.region, probe_url: u, tz: Intl.DateTimeFormat().resolvedOptions().timeZone, lang: navigator.language}};
      }}
    }} catch (e) {{
      lastErr = String(e);
    }}
  }}
  return {{region: null, err: lastErr, tz: Intl.DateTimeFormat().resolvedOptions().timeZone, lang: navigator.language}};
}})()''')
print("PREFLIGHT_US_GATE:", json.dumps(us_probe, ensure_ascii=False))
assert (us_probe or {}).get("region") == "US", f"Refusing to post: TikTok exit IP is not US ({us_probe})"
assert (us_probe or {}).get("tz") == "America/Los_Angeles", f"Timezone override failed ({us_probe})"

q = None
for _ in range(15):
    doc = cdp("DOM.getDocument", session_id=sid, depth=-1)
    q = cdp("DOM.querySelector", session_id=sid, nodeId=doc["root"]["nodeId"], selector='input[type="file"]')
    if q and q.get("nodeId"):
        break
    time.sleep(1.0)
assert q and q.get("nodeId"), "No video file input found on TikTok Studio upload page"

cdp("DOM.setFileInputFiles", session_id=sid, nodeId=q["nodeId"], files=[CFG["video"]])
for i in range(45):
    time.sleep(2.0)
    if "Uploaded" in (eval_js("document.body.innerText.slice(0, 1200)") or ""):
        print(f"Uploaded at step {i}")
        break
else:
    raise RuntimeError("Video upload did not finish within 90s")

# Dismiss optional onboarding modal
eval_js('''(() => {
  for (const label of ['Turn on', 'Got it']) {
    const b = [...document.querySelectorAll('button')].find(x => (x.innerText || '').trim() === label && x.offsetWidth > 0);
    if (b) b.click();
  }
})()''')
time.sleep(0.6)

# Clear DraftJS caption to exact 0/4000
eval_js("document.querySelector('[contenteditable=\"true\"]')?.focus()")
time.sleep(0.2)
cdp("Input.dispatchKeyEvent", session_id=sid, type="keyDown", modifiers=4, key="a", code="KeyA", windowsVirtualKeyCode=65, commands=["selectAll"])
cdp("Input.dispatchKeyEvent", session_id=sid, type="keyUp", modifiers=4, key="a", code="KeyA", windowsVirtualKeyCode=65)
time.sleep(0.15)
cdp("Input.dispatchKeyEvent", session_id=sid, type="keyDown", key="Backspace", code="Backspace", windowsVirtualKeyCode=8, commands=["deleteBackward"])
cdp("Input.dispatchKeyEvent", session_id=sid, type="keyUp", key="Backspace", code="Backspace", windowsVirtualKeyCode=8)
time.sleep(0.4)
assert get_counter() == 0, f"Caption editor did not clear to 0/4000 (got {get_counter()})"

cdp("Input.insertText", session_id=sid, text=CFG["caption"])
time.sleep(0.8)
cdp("Input.dispatchKeyEvent", session_id=sid, type="keyDown", key="Escape", code="Escape", windowsVirtualKeyCode=27)
cdp("Input.dispatchKeyEvent", session_id=sid, type="keyUp", key="Escape", code="Escape", windowsVirtualKeyCode=27)
time.sleep(0.4)
print("Caption counter:", get_counter())

# Attach TikTok Shop product across pagination pages 1..6
eval_js("([...document.querySelectorAll('button')].find(x => (x.innerText || '').trim() === 'Add'))?.click()")
time.sleep(1.2)
eval_js("(() => { const bs = [...document.querySelectorAll('button')].filter(x => (x.innerText || '').trim() === 'Next' && !x.disabled); bs[bs.length-1]?.click(); })()")
time.sleep(2.5)

pid_js = json.dumps(CFG["product_id"])
found_row = False
for page_num in range(1, 7):
    hit = eval_js(f'''(() => {{
      const row = [...document.querySelectorAll('tr, [role="row"]')].find(r => (r.innerText || '').includes({pid_js}));
      if (!row) return false;
      (row.querySelector('input') || row).click();
      return true;
    }})()''')
    if hit:
        found_row = True
        break
    next_p = json.dumps(str(page_num + 1))
    moved = eval_js(f'''(() => {{
      const els = [...document.querySelectorAll('button, li, a')].filter(x => (x.innerText || '').trim() === {next_p});
      if (!els.length) return false;
      els[els.length - 1].click();
      return true;
    }})()''')
    if not moved:
        break
    time.sleep(1.8)

assert found_row, f"Product ID {CFG['product_id']} not found in Add product links modal"
time.sleep(0.8)
eval_js("(() => { const bs = [...document.querySelectorAll('button')].filter(x => (x.innerText || '').trim() === 'Next' && !x.disabled); bs[bs.length-1]?.click(); })()")
time.sleep(1.5)

label_js = json.dumps(CFG["cart_label"])
label_res = eval_js(f'''(() => {{
  const inps = [...document.querySelectorAll('input[type="text"], input:not([type]), textarea')].filter(el => el.offsetWidth > 0 && (el.value || '').length > 0);
  const inp = inps[inps.length - 1];
  if (!inp) return 'NO_INP';
  const proto = inp.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(proto, 'value').set.call(inp, {label_js});
  inp.dispatchEvent(new Event('input', {{bubbles: true}}));
  inp.dispatchEvent(new Event('change', {{bubbles: true}}));
  const bs = [...document.querySelectorAll('button')].filter(x => (x.innerText || '').trim() === 'Add' && !x.disabled);
  bs[bs.length - 1]?.click();
  return 'ADDED:' + inp.value;
}})()''')
print("Cart label result:", label_res)
time.sleep(1.5)

stem_js = json.dumps(CFG["stem"])
chk = eval_js(f'''(() => {{
  const text = document.querySelector('[contenteditable="true"]')?.innerText || '';
  const body = document.body.innerText;
  const counter = (body.match(/(\\d+)\\/4000/) || [])[0] || '';
  const b = [...document.querySelectorAll('button')].find(x => (x.innerText || '').trim() === 'Post');
  return {{
    counter,
    uploaded: body.includes('Uploaded'),
    hasCart: body.includes({label_js}),
    noFilename: !text.includes({stem_js}),
    postDisabled: b ? b.disabled : null
  }};
}})()''')
print("Pre-Post check:", chk)
assert chk["uploaded"] and chk["hasCart"] and chk["noFilename"] and chk["postDisabled"] is False, f"Pre-post failed: {chk}"

if CFG["dry_run"]:
    print("DRY_RUN_COMPLETE: Ready to post!")
else:
    eval_js("([...document.querySelectorAll('button')].find(x => (x.innerText || '').trim() === 'Post'))?.click()")
    time.sleep(2.5)
    eval_js('''(() => {
      const targets = new Set(['post now', 'continue to post']);
      const c = [...document.querySelectorAll('button')].find(x => targets.has((x.innerText || '').trim().toLowerCase()) && x.offsetWidth > 0 && !x.disabled);
      if (c) c.click();
    })()''')
    for _ in range(20):
        time.sleep(1.5)
        if "/content" in (eval_js("location.href") or ""):
            break
    time.sleep(2.5)
    final_url = eval_js("location.href") or ""
    print("PUBLISHED_URL:", final_url)
    assert "/content" in final_url, f"Did not redirect to /content after Post (still on {final_url})"
    print("TOP_POSTS:\n", (eval_js("document.body.innerText.slice(0, 1200)") or ""))
    video_links = eval_js('''(() => {
      const hrefs = [...new Set([...document.querySelectorAll('a[href*="/video/"]')].map(a => a.href))].slice(0, 10);
      const ids = new Set();
      for (const h of hrefs) {
        const m = h.match(/\\/video\\/(7[0-9]{18})/);
        if (m) ids.add(m[1]);
      }
      for (const el of document.querySelectorAll('[data-e2e], img[src], a[href]')) {
        for (const v of [el.getAttribute('href') || '', el.getAttribute('src') || '', el.getAttribute('data-e2e') || '']) {
          for (const m of v.matchAll(/7[0-9]{18}/g)) ids.add(m[0]);
        }
      }
      for (const p of performance.getEntriesByType('resource')) {
        for (const m of (p.name || '').matchAll(/7[0-9]{18}/g)) ids.add(m[0]);
      }
      return JSON.stringify({hrefs, ids: [...ids].slice(0, 15)});
    })()''')
    print("VIDEO_LINKS:", video_links)
"""


def find_browser_harness(explicit_bin: str | None) -> Path:
    candidates = [
        explicit_bin,
        os.environ.get("BROWSER_HARNESS_BIN"),
        shutil.which("browser-harness"),
        str(Path.home() / ".local" / "bin" / "browser-harness"),
    ]
    for c in candidates:
        if c and Path(c).exists():
            return Path(c)
    sys.exit("browser-harness not found; pass --browser-harness or set BROWSER_HARNESS_BIN")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True, help="Absolute path to clean 9:16 MP4 video")
    ap.add_argument("--caption", required=True, help="Compliant English caption + hashtags")
    ap.add_argument("--product-id", required=True, help="19-digit TikTok Shop US Product ID")
    ap.add_argument("--cart-label", required=True, help="Clean <=30 char Orange Cart badge label")
    ap.add_argument("--probe-url", default="", help="Optional fallback TikTok URL for US region probe")
    ap.add_argument("--browser-harness", default="", help="Optional explicit path to browser-harness binary")
    ap.add_argument("--dry-run", action="store_true", help="Fill everything and verify without clicking Post")
    args = ap.parse_args()

    vid = Path(args.video).resolve()
    if not vid.exists():
        sys.exit(f"Video not found: {vid}")
    if len(args.cart_label) > 30:
        sys.exit(f"--cart-label exceeds TikTok 30-char limit ({len(args.cart_label)} chars): {args.cart_label}")
    bh_bin = find_browser_harness(args.browser_harness or None)

    cfg = {
        "video": str(vid),
        "caption": args.caption,
        "product_id": args.product_id,
        "cart_label": args.cart_label,
        "probe_url": args.probe_url,
        "dry_run": args.dry_run,
        "stem": vid.stem[:12],
    }
    env = os.environ.copy()
    env["TK_POST_CFG"] = json.dumps(cfg, ensure_ascii=False)
    proc = subprocess.run([str(bh_bin)], input=RUNNER_CODE, text=True, env=env)
    sys.exit(proc.returncode)


if __name__ == "__main__":
    main()
