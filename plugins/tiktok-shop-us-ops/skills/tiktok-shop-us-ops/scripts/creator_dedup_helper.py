#!/usr/bin/env python3
"""
Deduplication & Wave Counter Helper for US TikTok Shop Automated Affiliate Outreach.
- Reads an existing invited-creators markdown ledger (extracting all unique @handles & highest Wave N).
- Exports a clean dedup exclusion list before launching Wave N+1.
- Optionally appends a completed Wave's Plan ID, handles, and IM list back into the ledger.

Usage:
  # Check status & next wave number + write clean dedup exclusion list
  python3 creator_dedup_helper.py \
    --log /path/to/tk_invited_creators_log.md \
    --write-dedup /path/to/dedup_handles.txt

  # Append newly completed Wave N to the ledger
  python3 creator_dedup_helper.py \
    --log /path/to/tk_invited_creators_log.md \
    --append-wave 16 \
    --plan-name "Brand VIP 18% Wave 16" \
    --plan-id "7718xxxxxxxxxxxxxxx" \
    --theme "Cutebee / Rolife / DIY miniature" \
    --handles "@user1,@user2,..." \
    --im-handles "@user1,@user2" \
    --remaining-quota 415
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
from pathlib import Path

HANDLE_RE = re.compile(r"@([A-Za-z0-9._]+)")
WAVE_RE = re.compile(r"(?:Wave\s+|第\s*)(\d+)", re.IGNORECASE)


def parse_log(log_path: Path, extra_exclude: set[str] | None = None) -> tuple[list[str], int]:
    if not log_path.exists():
        return [], 0
    text = log_path.read_text(encoding="utf-8")
    seen: set[str] = set()
    ordered: list[str] = []
    excluded = {h.lower() for h in (extra_exclude or set())}
    for m in HANDLE_RE.finditer(text):
        h = "@" + m.group(1).rstrip(".,;:)")
        low = h.lower()
        # Filter out email domains like @yourdomain.com and own official accounts
        if low.endswith((".com", ".net", ".org", ".io", ".cn")) or low in excluded:
            continue
        if low not in seen:
            seen.add(low)
            ordered.append(h)
    waves = [int(m.group(1)) for m in WAVE_RE.finditer(text)]
    max_wave = max(waves) if waves else 0
    return ordered, max_wave


def clean_handle_list(raw: str) -> list[str]:
    out = []
    seen = set()
    for part in re.split(r"[\s,，、]+", raw.strip()):
        if not part:
            continue
        h = part if part.startswith("@") else f"@{part}"
        low = h.lower()
        if low not in seen:
            seen.add(low)
            out.append(h)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True, help="Path to invited creators markdown ledger")
    ap.add_argument("--write-dedup", help="Write comma-separated dedup exclusion list to file")
    ap.add_argument("--exclude-handles", default="", help="Own official @handles to ignore when parsing log")
    ap.add_argument("--append-wave", type=int, help="Append completed Wave N to the ledger")
    ap.add_argument("--plan-name", default="", help="Targeted collaboration plan name")
    ap.add_argument("--plan-id", default="", help="Targeted collaboration plan ID")
    ap.add_argument("--theme", default="", help="Search keyword theme")
    ap.add_argument("--handles", default="", help="Comma/space-separated newly invited @handles")
    ap.add_argument("--im-handles", default="", help="Comma/space-separated @handles messaged via IM")
    ap.add_argument("--remaining-quota", type=int, default=-1, help="Updated remaining invite quota")
    ap.add_argument("--total-quota", type=int, default=1000, help="Total monthly/starter invite quota")
    args = ap.parse_args()

    log_path = Path(args.log)
    own_excluded = set(clean_handle_list(args.exclude_handles))
    existing, max_wave = parse_log(log_path, own_excluded)

    if args.append_wave is not None:
        new_handles = clean_handle_list(args.handles)
        im_set = {h.lower() for h in clean_handle_list(args.im_handles)}
        existing_low = {h.lower() for h in existing}
        added = [h for h in new_handles if h.lower() not in existing_low]
        formatted = ", ".join(
            f"`{h}` *(IM)*" if h.lower() in im_set else f"`{h}`" for h in new_handles
        )
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        quota_str = (
            f"`{args.remaining_quota} / {args.total_quota:,}`"
            if args.remaining_quota >= 0
            else "待确认"
        )
        block = (
            f"\n\n### Wave {args.append_wave}：`{args.plan_name}`（ID `{args.plan_id}` · {now} GMT+8）\n"
            f"- **关键词池**：`{args.theme}` | **本波新增**：`{len(new_handles)}` 人（净新增去重 `{len(added)}` 人）"
            f" | **0 额度直聊 IM**：`{len(im_set)}` 人 | **剩余额度**：{quota_str}\n"
            f"- **名单**：{formatted}\n"
        )
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as f:
            f.write(block)
        existing, max_wave = parse_log(log_path, own_excluded)

    if args.write_dedup:
        dedup_path = Path(args.write_dedup)
        dedup_path.parent.mkdir(parents=True, exist_ok=True)
        dedup_path.write_text(
            f"# Excluded Already-Invited Handles ({len(existing)} total, through Wave {max_wave})\n"
            + ", ".join(existing)
            + "\n",
            encoding="utf-8",
        )

    print(
        json.dumps(
            {
                "log": str(log_path),
                "unique_invited_count": len(existing),
                "last_wave": max_wave,
                "next_wave": max_wave + 1,
                "dedup_written": args.write_dedup or None,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
