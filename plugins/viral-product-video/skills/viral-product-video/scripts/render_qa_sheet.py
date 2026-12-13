#!/usr/bin/env python3
"""Render a dense QA contact sheet for all MP4s in a render directory,
with automatic [LIP-SYNC] / [VO] / audio-stream badges and expected spoken slot window markers.

Usage:
  python3 render_qa_sheet.py --dir renders/v1
  python3 render_qa_sheet.py --dir renders/v1 --doc shots.json
"""
import argparse
import glob
import json
import os
import subprocess
from PIL import Image, ImageDraw


def load_shot_meta(render_dir, doc_arg):
    candidates = []
    if doc_arg:
        candidates.append(doc_arg)
    candidates.extend([
        os.path.join(os.getcwd(), "shots.json"),
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(render_dir))), "shots.json"),
    ])
    meta = {}
    for p in candidates:
        if p and os.path.exists(p):
            try:
                doc = json.load(open(p, encoding="utf-8"))
                for s in doc.get("shots") or []:
                    meta[s["id"]] = s
                break
            except Exception:
                pass
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="Directory containing S1.mp4, S2.mp4, ...")
    ap.add_argument("--doc", default="", help="Optional shots.json to annotate lip_sync & expected_duration")
    ap.add_argument("--out", default="", help="Output PNG path (defaults to <dir>/qa_sheet_all.png)")
    args = ap.parse_args()

    mp4s = sorted(glob.glob(os.path.join(args.dir, "*.mp4")))
    if not mp4s:
        raise SystemExit(f"No .mp4 files found in {args.dir}")

    shot_meta = load_shot_meta(args.dir, args.doc)
    times = [0.2, 1.2, 2.2, 3.2, 4.4]
    qa_dir = os.path.join(args.dir, "qa_dense")
    os.makedirs(qa_dir, exist_ok=True)

    W, H = 270, 480
    sheet = Image.new("RGB", (W * len(times), H * len(mp4s)), (20, 20, 20))
    draw = ImageDraw.Draw(sheet)

    for r, mp4 in enumerate(mp4s):
        sid = os.path.splitext(os.path.basename(mp4))[0]
        s_info = shot_meta.get(sid, {})
        lip_sync = bool(s_info.get("lip_sync", False))
        exp_dur = s_info.get("expected_duration")

        info = json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate", "-of", "json", mp4],
            capture_output=True, text=True, check=True,
        ).stdout)
        dur = float(info["format"]["duration"])
        has_audio = any(x.get("codec_type") == "audio" for x in info["streams"])
        st = [(x.get("codec_type"), x.get("width"), x.get("height"), x.get("r_frame_rate")) for x in info["streams"]]
        tag_str = "LIP-SYNC" if lip_sync else ("VO" if s_info.get("spoken_text") else "VIS")
        aud_str = "AUD" if has_audio else "MUTE"
        print(f"{sid} [{tag_str}|{aud_str}]: dur={dur:.2f}s expected={exp_dur} streams={st}")

        for c, t in enumerate(times):
            t_use = min(t, max(0.0, dur - 0.15))
            fp = os.path.join(qa_dir, f"{sid}_{t:.1f}.png")
            subprocess.run(
                ["ffmpeg", "-loglevel", "error", "-y", "-ss", str(t_use), "-i", mp4,
                 "-update", "1", "-frames:v", "1", fp],
                check=True,
            )
            im = Image.open(fp).resize((W, H), Image.LANCZOS)
            sheet.paste(im, (c * W, r * H))

            in_window = (exp_dur is None) or (t_use <= float(exp_dur) + 0.15)
            lbl_color = (255, 220, 0) if in_window else (150, 150, 150)
            draw.rectangle([c * W + 4, r * H + 4, c * W + 150, r * H + 28], fill=(0, 0, 0))
            draw.text((c * W + 10, r * H + 9), f"{sid} @ {t_use:.1f}s", fill=lbl_color)

            if c == 0:
                badge_bg = (180, 35, 105) if lip_sync else ((25, 115, 165) if s_info.get("spoken_text") else (55, 55, 55))
                badge_txt = f"{tag_str} | {aud_str}" + (f" | {float(exp_dur):.1f}s" if exp_dur else "")
                draw.rectangle([c * W + 4, r * H + 32, c * W + 215, r * H + 56], fill=badge_bg)
                draw.text((c * W + 10, r * H + 37), badge_txt, fill=(255, 255, 255))

    out_png = args.out or os.path.join(args.dir, "qa_sheet_all.png")
    sheet.save(out_png)
    print("SAVED ->", out_png)


if __name__ == "__main__":
    main()
