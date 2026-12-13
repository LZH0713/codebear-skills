#!/usr/bin/env python3
"""Stage-5 Voice-First Video Assembler & Deliverable Packager for viral-product-video.

Features:
  - Normalizes all shots to 1080x1920 30fps (Lanczos + subtle unsharp) with zero audio-drift transitions
    (hard cut, 0.20s dip-to-black, 0.22s white flash)
  - Supports `--preview-from-keyframes` animatic mode (smooth Ken Burns motion from keyframes/source images)
    so you can audition full spoken pacing, subtitles, SFX, and BGM ducking BEFORE spending video credits
  - Single-Master Voiceover sync: locks lip_sync shots to frame 0 (`ss=0.0`) and replaces raw video audio
    with crystal-clear `assets/vo/master_vo.wav` (prevents cross-shot timbre/reverb jumps)
  - 4-track broadcast audio mix: Master VO (-16 LUFS) + Commercial BGM with automatic sidechain ducking
    + 100% zero-copyright synthesized tactile SFX (click / glow / slide / whoosh) + alimiter=0.95
  - 2x-supersampled PIL RGBA safe-zone subtitles (Meta Reels safe zone: top>=220px, y_bottom<=1500px)
    + ending CTA price/trust card
  - Generates full Stage-5 delivery pack:
      1) final/<output>.mp4 (+ ffprobe check)
      2) final/qa_final_sheet.png (12-frame final visual QA sheet)
      3) covers/cover_1..4.png (1080x1920)
      4) images/static-11.png, static-45.png, static-916.png

Usage:
  python3 assemble_video.py --doc shots.json --renders renders/v1
  python3 assemble_video.py --doc shots.json --preview-from-keyframes --out final/preview_animatic_916.mp4
"""
import argparse
import json
import math
import os
import random
import re
import struct
import subprocess
import wave
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 30
SAFE_TOP = 220
SAFE_BOTTOM = 1500  # 1920 - 420 = 1500px Meta Reels safe zone

LATIN_BOLD_FONTS = [
    "/System/Library/Fonts/Supplemental/Arial Black.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/HelveticaNeue.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
LATIN_MED_FONTS = [
    "/System/Library/Fonts/HelveticaNeue.ttc",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
CJK_BOLD_FONTS = [
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
]


def has_cjk(text):
    return bool(re.search(r"[\u4e00-\u9fff]", text or ""))


def load_font(size, bold=True, cjk=False):
    candidates = CJK_BOLD_FONTS if cjk else (LATIN_BOLD_FONTS if bold else LATIN_MED_FONTS)
    for path in candidates:
        if os.path.exists(path):
            try:
                if path.endswith("HelveticaNeue.ttc"):
                    return ImageFont.truetype(path, size, index=1 if bold else 10)
                if path.endswith("Hiragino Sans GB.ttc"):
                    return ImageFont.truetype(path, size, index=2 if bold else 0)
                return ImageFont.truetype(path, size)
            except Exception:
                try:
                    return ImageFont.truetype(path, size)
                except Exception:
                    continue
    return ImageFont.load_default()


def probe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def probe_summary(path):
    info = json.loads(subprocess.run(
        ["ffprobe", "-v", "error",
         "-show_entries", "format=duration,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate",
         "-of", "json", path],
        capture_output=True, text=True, check=True,
    ).stdout)
    return info


def synthesize_sfx_wav(kind, out_wav, sr=48000):
    """Synthesize 100% zero-copyright tactile SFX locally using pure math."""
    rng = random.Random(42)
    samples = []
    if kind == "click":
        dur = 0.055
        n = int(sr * dur)
        for i in range(n):
            t = i / sr
            env = math.exp(-t * 95.0)
            tone = 0.65 * math.sin(2 * math.pi * 2400 * t) + 0.35 * math.sin(2 * math.pi * 4900 * t)
            noise = (rng.random() * 2 - 1) * math.exp(-t * 160.0) * 0.45
            samples.append(max(-0.95, min(0.95, (tone * env + noise) * 0.85)))
    elif kind == "glow":
        dur = 0.32
        n = int(sr * dur)
        for i in range(n):
            t = i / sr
            env = min(1.0, t / 0.035) * math.exp(-max(0.0, t - 0.035) * 9.0)
            v = (
                0.50 * math.sin(2 * math.pi * 587.33 * t)
                + 0.32 * math.sin(2 * math.pi * 880.0 * t)
                + 0.18 * math.sin(2 * math.pi * 1174.66 * t)
            )
            samples.append(max(-0.95, min(0.95, v * env * 0.65)))
    elif kind == "slide":
        dur = 0.30
        n = int(sr * dur)
        lp = 0.0
        for i in range(n):
            t = i / sr
            env = math.sin(math.pi * (t / dur)) ** 0.7
            freq = 420.0 + 980.0 * (t / dur)
            metallic = 0.30 * math.sin(2 * math.pi * freq * t)
            raw_n = rng.random() * 2 - 1
            lp = 0.86 * lp + 0.14 * raw_n
            samples.append(max(-0.95, min(0.95, (metallic + lp * 0.55) * env * 0.55)))
    else:  # whoosh
        dur = 0.24
        n = int(sr * dur)
        lp = 0.0
        for i in range(n):
            t = i / sr
            env = math.sin(math.pi * (t / dur)) ** 1.3
            raw_n = rng.random() * 2 - 1
            alpha = 0.06 + 0.18 * math.sin(math.pi * (t / dur))
            lp = (1.0 - alpha) * lp + alpha * raw_n
            samples.append(max(-0.95, min(0.95, lp * env * 1.4)))

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for s in samples:
            val = int(max(-32767, min(32767, s * 32767)))
            frames.extend(struct.pack("<hh", val, val))
        wf.writeframes(bytes(frames))
    return out_wav


def render_subtitle_overlay_png(text, out_png, center_y=1380, font_size=54, max_width=920):
    """2x-supersampled true-alpha rounded-pill subtitle PNG strictly inside Meta Reels safe zone."""
    S = 2
    SW, SH = W * S, H * S
    canvas = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    cjk = has_cjk(text)

    # Wrap to at most 2 lines
    sz = font_size * S
    f = load_font(sz, bold=True, cjk=cjk)
    meas = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    def text_w(s, font_obj):
        bb = meas.textbbox((0, 0), s, font=font_obj)
        return bb[2] - bb[0], bb[3] - bb[1], bb[1]

    tw, _, _ = text_w(text, f)
    lines = [text]
    if tw > max_width * S:
        if cjk:
            mid = len(text) // 2
            lines = [text[:mid], text[mid:]]
        else:
            words = text.split()
            if len(words) >= 2:
                best = None
                for k in range(1, len(words)):
                    l1, l2 = " ".join(words[:k]), " ".join(words[k:])
                    w1, _, _ = text_w(l1, f)
                    w2, _, _ = text_w(l2, f)
                    score = max(w1, w2)
                    if best is None or score < best[0]:
                        best = (score, [l1, l2])
                lines = best[1]

    # Auto-shrink if any line still exceeds max_width
    max_line_w = max(text_w(l, f)[0] for l in lines)
    if max_line_w > max_width * S:
        sz = max(32 * S, int(sz * (max_width * S) / max_line_w))
        f = load_font(sz, bold=True, cjk=cjk)

    metrics = []
    for l in lines:
        lw, lh, top_off = text_w(l, f)
        metrics.append((l, lw, lh, top_off))
    gap = int(sz * 0.24)
    tot_h = sum(m[2] for m in metrics) + gap * (len(metrics) - 1)
    pad_x, pad_y = 34 * S, 20 * S
    bw = max(m[1] for m in metrics) + pad_x * 2
    bh = tot_h + pad_y * 2

    # Enforce Meta Reels safe zone: top >= SAFE_TOP, bottom <= SAFE_BOTTOM
    cy = center_y * S
    y0 = cy - bh // 2
    if y0 < SAFE_TOP * S:
        y0 = SAFE_TOP * S
    if y0 + bh > SAFE_BOTTOM * S:
        y0 = SAFE_BOTTOM * S - bh
    x0 = (SW - bw) // 2

    bg_layer = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    ImageDraw.Draw(bg_layer).rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=22 * S, fill=(0, 0, 0, 215))
    canvas = Image.alpha_composite(canvas, bg_layer)

    txt_layer = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt_layer)
    y = y0 + pad_y
    for l, lw, lh, top_off in metrics:
        td.text(((SW - lw) // 2, int(y - top_off)), l, font=f, fill=(255, 255, 255, 255))
        y += lh + gap
    canvas = Image.alpha_composite(canvas, txt_layer)

    canvas.resize((W, H), Image.LANCZOS).save(out_png)
    return out_png


def render_cta_overlay_png(cta, out_png):
    """Render Meta Reels safe-zone ending CTA price + trust policy card (price 84px, policy 28-33px)."""
    S = 2
    SW, SH = W * S, H * S
    canvas = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    meas = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    rows = []
    if cta.get("title"):
        rows.append((cta["title"], 38, True, (235, 235, 235, 255)))
    if cta.get("price"):
        rows.append((cta["price"], int(cta.get("price_size", 84)), True, (255, 255, 255, 255)))
    if cta.get("promo"):
        rows.append((cta["promo"], 32, True, (255, 214, 120, 255)))
    if cta.get("policy"):
        rows.append((cta["policy"], int(cta.get("policy_size", 30)), False, (230, 230, 230, 255)))

    measured = []
    max_w = 920 * S
    for txt, base_sz, bold, col in rows:
        cjk = has_cjk(txt)
        sz = base_sz * S
        f = load_font(sz, bold=bold, cjk=cjk)
        bb = meas.textbbox((0, 0), txt, font=f)
        tw = bb[2] - bb[0]
        if tw > max_w:
            sz = max(22 * S, int(sz * max_w / tw))
            f = load_font(sz, bold=bold, cjk=cjk)
            bb = meas.textbbox((0, 0), txt, font=f)
            tw = bb[2] - bb[0]
        th = bb[3] - bb[1]
        measured.append((txt, f, tw, th, bb[1], col))

    gap = 18 * S
    pad_x, pad_y = 44 * S, 30 * S
    tot_h = sum(m[3] for m in measured) + gap * max(0, len(measured) - 1)
    bw = min(980 * S, max(m[2] for m in measured) + pad_x * 2)
    bh = tot_h + pad_y * 2

    y_bottom = min(SAFE_BOTTOM * S, int(cta.get("y_bottom", 1480)) * S)
    y0 = max(SAFE_TOP * S, y_bottom - bh)
    x0 = (SW - bw) // 2

    bg = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    ImageDraw.Draw(bg).rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=28 * S, fill=(10, 10, 10, 222))
    canvas = Image.alpha_composite(canvas, bg)

    tl = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    td = ImageDraw.Draw(tl)
    y = y0 + pad_y
    for txt, f, tw, th, top_off, col in measured:
        td.text(((SW - tw) // 2, int(y - top_off)), txt, font=f, fill=col)
        y += th + gap
    canvas = Image.alpha_composite(canvas, tl)
    canvas.resize((W, H), Image.LANCZOS).save(out_png)
    return out_png, y0 // S


def make_animatic_clip(img_path, dur_s, out_mp4, idx=0, grade=None):
    """Build a smooth 1080x1920 30fps Ken Burns motion clip from a still keyframe/product image."""
    frames = max(15, int(round(dur_s * FPS)))
    zoom_dir = "min(zoom+0.0009,1.12)" if idx % 2 == 0 else "if(eq(on,1),1.10,max(zoom-0.0009,1.0))"
    vf_parts = [
        "scale=1280:2276:flags=lanczos:force_original_aspect_ratio=increase",
        "crop=1280:2276",
        f"zoompan=z='{zoom_dir}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}",
        "unsharp=5:5:0.45:5:5:0.0",
        "setsar=1",
    ]
    if grade:
        vf_parts.append(f"eq={grade}")
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-i", img_path,
         "-vf", ",".join(vf_parts), "-t", f"{dur_s:.3f}",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "18", "-an", out_mp4],
        check=True,
    )


def prepare_shot_clip(shot, renders_dir, target_dur, out_mp4, cwd, preview_mode=False,
                      in_trans="hard", out_trans="hard", idx=0):
    """Normalize one shot clip to exact target_dur with zero-drift transitions."""
    sid = shot["id"]
    lip_sync = bool(shot.get("lip_sync", False))
    grade = shot.get("grade")

    if preview_mode:
        src_img = os.path.join(cwd, shot.get("preview_image") or shot["keyframe"])
        if not os.path.exists(src_img):
            raise FileNotFoundError(f"[{sid}] Missing preview/keyframe image: {src_img}")
        raw_tmp = out_mp4 + ".raw.mp4"
        make_animatic_clip(src_img, target_dur, raw_tmp, idx=idx, grade=None)
        src_mp4 = raw_tmp
        ss = 0.0
    else:
        src_mp4 = os.path.join(renders_dir, f"{sid}.mp4")
        if not os.path.exists(src_mp4):
            raise FileNotFoundError(f"[{sid}] Missing rendered video shot: {src_mp4}")
        raw_tmp = None
        if shot.get("cut"):
            ss = float(shot["cut"][0])
        else:
            # CRITICAL: lip_sync shots start at 0.0s to stay frame-locked to driven audio!
            ss = 0.0 if lip_sync else 0.15

    raw_dur = probe_duration(src_mp4)
    avail = max(0.2, raw_dur - ss)

    vf = [
        f"scale={W}:{H}:flags=lanczos:force_original_aspect_ratio=increase",
        f"crop={W}:{H}",
        f"fps={FPS}",
        "unsharp=5:5:0.45:5:5:0.0",
        "setsar=1",
    ]
    if grade:
        vf.append(f"eq={grade}")

    if avail < target_dur - 0.03:
        shortfall = target_dur - avail
        if (not lip_sync) and (target_dur / avail <= 1.22):
            vf.append(f"setpts={target_dur / avail:.4f}*PTS")
        else:
            vf.append(f"tpad=stop_mode=clone:stop_duration={shortfall + 0.15:.3f}")

    # Zero-drift transitions centered on cut boundary (preserves exact voiceover timeline!)
    if in_trans == "black":
        vf.append("fade=t=in:st=0:d=0.10:color=black")
    elif in_trans == "flash":
        vf.append("fade=t=in:st=0:d=0.11:color=white")

    if out_trans == "black" and target_dur > 0.3:
        vf.append(f"fade=t=out:st={max(0.0, target_dur - 0.10):.3f}:d=0.10:color=black")
    elif out_trans == "flash" and target_dur > 0.3:
        vf.append(f"fade=t=out:st={max(0.0, target_dur - 0.11):.3f}:d=0.11:color=white")

    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{ss:.3f}", "-i", src_mp4,
         "-t", f"{target_dur:.3f}", "-vf", ",".join(vf),
         "-r", str(FPS), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "17", "-an", out_mp4],
        check=True,
    )
    if raw_tmp and os.path.exists(raw_tmp):
        os.remove(raw_tmp)


def render_final_qa_sheet(mp4_path, out_png, count=12):
    dur = probe_duration(mp4_path)
    cols, rows = 4, 3
    tw, th = 270, 480
    sheet = Image.new("RGB", (tw * cols, th * rows), (16, 16, 16))
    draw = ImageDraw.Draw(sheet)
    tmp_dir = os.path.join(os.path.dirname(out_png), "_qa_tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    for i in range(count):
        ts = round((i + 0.35) * dur / count, 2)
        ts = min(max(0.05, ts), max(0.05, dur - 0.08))
        fp = os.path.join(tmp_dir, f"f_{i:02d}.png")
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-ss", str(ts), "-i", mp4_path,
             "-update", "1", "-frames:v", "1", fp],
            check=True,
        )
        im = Image.open(fp).resize((tw, th), Image.LANCZOS)
        r, c = divmod(i, cols)
        sheet.paste(im, (c * tw, r * th))
        # Draw subtle Meta Reels safe-zone guide line at y_bottom=1500 (scaled to th)
        safe_y = int(r * th + th * (SAFE_BOTTOM / H))
        draw.line([(c * tw, safe_y), (c * tw + tw, safe_y)], fill=(0, 210, 140), width=1)
        draw.rectangle([c * tw + 4, r * th + 4, c * tw + 94, r * th + 28], fill=(0, 0, 0))
        draw.text((c * tw + 10, r * th + 9), f"{ts:04.2f}s", fill=(255, 220, 0))
    sheet.save(out_png)
    for f in os.listdir(tmp_dir):
        os.remove(os.path.join(tmp_dir, f))
    os.rmdir(tmp_dir)
    return out_png


def export_covers_and_statics(mp4_path, hero_img_path, cwd):
    dur = probe_duration(mp4_path)
    covers_dir = os.path.join(cwd, "covers")
    os.makedirs(covers_dir, exist_ok=True)
    for idx, ratio in enumerate((0.12, 0.38, 0.65, 0.88), 1):
        ts = max(0.1, min(dur - 0.1, dur * ratio))
        out_c = os.path.join(covers_dir, f"cover_{idx}.png")
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{ts:.2f}", "-i", mp4_path,
             "-update", "1", "-frames:v", "1", out_c],
            check=True,
        )

    images_dir = os.path.join(cwd, "images")
    os.makedirs(images_dir, exist_ok=True)
    src = hero_img_path if (hero_img_path and os.path.exists(hero_img_path)) else os.path.join(covers_dir, "cover_2.png")
    im = Image.open(src).convert("RGB")

    def fit_crop(img, tw, th):
        sc = max(tw / img.width, th / img.height)
        nw, nh = int(round(img.width * sc)), int(round(img.height * sc))
        rsz = img.resize((nw, nh), Image.LANCZOS)
        x0, y0 = (nw - tw) // 2, (nh - th) // 2
        return rsz.crop((x0, y0, x0 + tw, y0 + th))

    fit_crop(im, 1080, 1080).save(os.path.join(images_dir, "static-11.png"))
    fit_crop(im, 1080, 1350).save(os.path.join(images_dir, "static-45.png"))
    fit_crop(im, 1080, 1920).save(os.path.join(images_dir, "static-916.png"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", default="shots.json")
    ap.add_argument("--renders", default="renders/v1", help="Directory containing S1.mp4, S2.mp4, ...")
    ap.add_argument("--vo-manifest", default="assets/vo/vo_manifest.json", help="Path to vo_manifest.json")
    ap.add_argument("--bgm", default="", help="Optional commercial BGM file (Pixabay/Mixkit)")
    ap.add_argument("--out", default="", help="Output MP4 path (defaults to assembly.output or final/ad_final_916.mp4)")
    ap.add_argument("--preview-from-keyframes", action="store_true",
                    help="Build animatic preview directly from keyframes/source images before generating videos")
    ap.add_argument("--skip-extras", action="store_true", help="Skip exporting covers/ and images/ static derivatives")
    args = ap.parse_args()

    cwd = os.getcwd()
    doc = json.load(open(os.path.join(cwd, args.doc), encoding="utf-8"))
    asm = doc.get("assembly") or {}
    shots = doc.get("shots") or []
    if not shots:
        raise SystemExit("No shots in shots.json")

    vo_manifest = None
    vo_path = os.path.join(cwd, args.vo_manifest)
    if os.path.exists(vo_path):
        vo_manifest = json.load(open(vo_path, encoding="utf-8"))
    vo_by_id = {s["id"]: s for s in (vo_manifest.get("shots") or [])} if vo_manifest else {}

    work_dir = os.path.join(cwd, "final", "_build")
    os.makedirs(work_dir, exist_ok=True)
    out_mp4 = os.path.join(cwd, args.out or asm.get("output") or "final/ad_final_916.mp4")
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)

    # 1) Determine exact duration per shot & prepare normalized clips
    shot_clips = []
    cut_events = []  # (time_s, sfx_kind)
    cursor_s = 0.0
    for idx, s in enumerate(shots):
        sid = s["id"]
        vm = vo_by_id.get(sid)
        if vm:
            target_dur = float(vm["slot_duration_s"])
        elif s.get("cut"):
            target_dur = round(float(s["cut"][1]) - float(s["cut"][0]), 3)
        else:
            target_dur = float(s.get("expected_duration") or s.get("target_duration") or 2.8)

        in_trans = shots[idx - 1].get("transition_out", "hard") if idx > 0 else "hard"
        out_trans = s.get("transition_out", "hard") if idx < len(shots) - 1 else "hard"
        clip_mp4 = os.path.join(work_dir, f"{idx:02d}_{sid}.mp4")

        prepare_shot_clip(
            s, os.path.join(cwd, args.renders), target_dur, clip_mp4, cwd,
            preview_mode=args.preview_from_keyframes,
            in_trans=in_trans, out_trans=out_trans, idx=idx,
        )
        shot_clips.append(clip_mp4)

        if s.get("sfx") and s["sfx"] != "none":
            sfx_at = max(0.0, cursor_s + float(s.get("sfx_offset_s", 0.08)))
            cut_events.append((sfx_at, s["sfx"]))
        if idx > 0 and in_trans == "flash":
            cut_events.append((max(0.0, cursor_s - 0.02), "whoosh"))

        print(f"  [CLIP] {sid}: {target_dur:.2f}s [{cursor_s:05.2f}s..{cursor_s + target_dur:05.2f}s] trans_out={out_trans}", flush=True)
        cursor_s = round(cursor_s + target_dur, 3)

    total_dur = cursor_s

    # 2) Concatenate video base
    concat_txt = os.path.join(work_dir, "clips.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for p in shot_clips:
            f.write(f"file '{os.path.abspath(p)}'\n")
    base_video = os.path.join(work_dir, "video_base.mp4")
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
         "-i", concat_txt, "-c", "copy", base_video],
        check=True,
    )

    # 3) Build safe-zone subtitle PNG overlays + optional ending CTA card (anti-overlap guaranteed)
    overlays = []  # (png_path, start_s, end_s)
    sub_y = int(asm.get("subtitle_y", 1380))
    sub_size = int(asm.get("subtitle_size", 52))

    cta = asm.get("cta_card")
    cta_start = None
    cta_top_y = None
    cta_overlay = None
    if cta:
        cta_dur = float(cta.get("duration_s", 2.6))
        cta_start = max(0.0, round(total_dur - cta_dur, 3))
        cta_png = os.path.join(work_dir, "cta_card.png")
        _, cta_top_y = render_cta_overlay_png(cta, cta_png)
        cta_overlay = (cta_png, cta_start, total_dur)

    if vo_manifest and vo_manifest.get("subtitles"):
        for idx, c in enumerate(vo_manifest["subtitles"]):
            st, en = float(c["start_s"]), float(c["end_s"])
            y_pos = sub_y
            if cta_start is not None and en > cta_start + 0.05:
                y_pos = max(SAFE_TOP + 80, cta_top_y - 80)
            png = os.path.join(work_dir, f"sub_{idx:03d}.png")
            render_subtitle_overlay_png(c["text"], png, center_y=y_pos, font_size=sub_size)
            overlays.append((png, st, en))
    else:
        # Fallback for visual_only mode using per-shot `subtitle` field
        t_cur = 0.0
        for idx, s in enumerate(shots):
            d = probe_duration(shot_clips[idx])
            if s.get("subtitle"):
                st, en = round(t_cur + 0.12, 3), round(t_cur + d - 0.10, 3)
                y_pos = int(s.get("subtitle_y", sub_y))
                if cta_start is not None and en > cta_start + 0.05:
                    y_pos = max(SAFE_TOP + 80, cta_top_y - 80)
                png = os.path.join(work_dir, f"sub_{idx:03d}.png")
                render_subtitle_overlay_png(s["subtitle"], png, center_y=y_pos, font_size=sub_size)
                overlays.append((png, st, en))
            t_cur += d

    if cta_overlay:
        overlays.append(cta_overlay)

    video_with_subs = os.path.join(work_dir, "video_subs.mp4")
    if overlays:
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", base_video]
        for png, _, _ in overlays:
            cmd.extend(["-i", png])
        fc = []
        cur_lbl = "[0:v]"
        for i, (_, st, en) in enumerate(overlays, 1):
            nxt = f"[v{i}]"
            fc.append(f"{cur_lbl}[{i}:v]overlay=0:0:enable='between(t,{st:.3f},{en:.3f})'{nxt}")
            cur_lbl = nxt
        cmd.extend([
            "-filter_complex", ";".join(fc),
            "-map", cur_lbl, "-r", str(FPS),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "17",
            video_with_subs,
        ])
        subprocess.run(cmd, check=True)
    else:
        video_with_subs = base_video

    # 4) Build 4-track voice-first audio mix (Master VO + Sidechain-Ducked BGM + Synthesized SFX + Limiter)
    bgm_rel = args.bgm or asm.get("bgm") or ""
    bgm_path = os.path.join(cwd, bgm_rel) if (bgm_rel and not os.path.isabs(bgm_rel)) else bgm_rel
    has_bgm = bool(bgm_path and os.path.exists(bgm_path))
    vo_wav = os.path.join(cwd, vo_manifest["master_wav"]) if (vo_manifest and vo_manifest.get("master_wav")) else ""
    has_vo = bool(vo_wav and os.path.exists(vo_wav))

    sfx_files = []
    for idx, (at_s, kind) in enumerate(cut_events):
        sp = os.path.join(work_dir, f"sfx_{idx:02d}_{kind}.wav")
        synthesize_sfx_wav(kind, sp)
        sfx_files.append((at_s, kind, sp))

    master_audio = os.path.join(work_dir, "audio_mix.wav")
    cmd = ["ffmpeg", "-loglevel", "error", "-y"]
    # Input 0: clean silence bed defining exact total_dur
    cmd.extend(["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"])
    fc = [f"[0:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS[bed]"]
    mix_inputs = ["[bed]"]
    in_idx = 1

    vo_idx = None
    if has_vo:
        cmd.extend(["-i", vo_wav])
        vo_idx = in_idx
        in_idx += 1
        vo_gain = float(asm.get("vo_volume", 1.0))
        vo_fmt = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"
        if has_bgm:
            fc.append(f"[{vo_idx}:a]{vo_fmt},volume={vo_gain:.2f},asplit=2[vo_main][vo_sc]")
        else:
            fc.append(f"[{vo_idx}:a]{vo_fmt},volume={vo_gain:.2f}[vo_main]")
        mix_inputs.append("[vo_main]")

    if has_bgm:
        cmd.extend(["-stream_loop", "-1", "-i", bgm_path])
        bgm_idx = in_idx
        in_idx += 1
        bgm_vol = float(asm.get("bgm_volume", 0.28 if not has_vo else 0.24))
        fade_out_st = max(0.0, total_dur - 1.0)
        bgm_chain = (
            f"[{bgm_idx}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
            f"atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,"
            f"volume={bgm_vol:.2f},afade=t=in:st=0:d=0.35,afade=t=out:st={fade_out_st:.3f}:d=1.0"
        )
        if has_vo:
            # Automatic voice-priority BGM ducking
            fc.append(f"{bgm_chain}[bgm_pre]")
            fc.append(
                "[bgm_pre][vo_sc]sidechaincompress=threshold=0.02:ratio=6:attack=35:release=320:makeup=1[bgm_out]"
            )
            mix_inputs.append("[bgm_out]")
        else:
            fc.append(f"{bgm_chain}[bgm_out]")
            mix_inputs.append("[bgm_out]")

    sfx_vol = float(asm.get("sfx_volume", 0.36))
    for i, (at_s, kind, sp) in enumerate(sfx_files):
        cmd.extend(["-i", sp])
        ms = max(0, int(round(at_s * 1000)))
        lbl = f"[sfx{i}]"
        fc.append(f"[{in_idx}:a]aresample=48000,volume={sfx_vol:.2f},adelay={ms}|{ms}{lbl}")
        mix_inputs.append(lbl)
        in_idx += 1

    fc.append(
        f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:normalize=0,"
        f"alimiter=limit=0.95,atrim=0:{total_dur:.3f}[aout]"
    )
    cmd.extend(["-filter_complex", ";".join(fc), "-map", "[aout]", "-c:a", "pcm_s16le", master_audio])
    subprocess.run(cmd, check=True)

    # 5) Mux final MP4
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y",
         "-i", video_with_subs, "-i", master_audio,
         "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-movflags", "+faststart", "-shortest", out_mp4],
        check=True,
    )

    # 6) Render 12-frame final QA sheet + covers + static derivatives
    qa_sheet = os.path.join(os.path.dirname(out_mp4), "qa_final_sheet.png")
    render_final_qa_sheet(out_mp4, qa_sheet)
    if not args.skip_extras:
        hero_rel = asm.get("hero_image") or (shots[0].get("preview_image") or shots[0].get("keyframe"))
        hero_abs = os.path.join(cwd, hero_rel) if hero_rel else ""
        export_covers_and_statics(out_mp4, hero_abs, cwd)

    meta = probe_summary(out_mp4)
    print(f"[DONE] Final MP4 -> {out_mp4}", flush=True)
    print(f"       QA Sheet  -> {qa_sheet}", flush=True)
    print(f"       ffprobe   -> dur={float(meta['format']['duration']):.2f}s streams={meta['streams']}", flush=True)


if __name__ == "__main__":
    main()
