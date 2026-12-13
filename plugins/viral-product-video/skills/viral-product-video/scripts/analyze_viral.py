#!/usr/bin/env python3
"""Stage-2 Viral Video Deconstructor & Spoken/Visual Original Script Generator.

Pipeline:
  1) Accepts a viral video URL (YouTube/IG/FB/TikTok/direct MP4 via yt-dlp) OR a local .mp4 file
  2) Extracts 1-fps contact sheet (timeline_sheet.png) + audio track (audio.wav)
  3) Extracts timestamped speech transcript via 3-tier fallback chain:
       a) yt-dlp native/auto subtitles (VTT/SRT -> clean deduplicated segments, zero extra deps)
       b) local faster-whisper or whisper CLI
       c) OpenAI-compatible /v1/audio/transcriptions API (OPENAI_API_KEY or TRANSCRIBE_KEY in .muse.env)
  4) Computes spoken pacing metrics (WPM / chars-per-sec, 0-3s hook line, per-beat cadence)
     and writes transcript.json, transcript.srt, transcript.txt
  5) Optionally calls muse-spark (via .muse.env) to deconstruct the viral video and
     generate an original spoken/visual script + shots.json draft compatible with
     build_voiceover.py -> run_muse.py -> assemble_video.py.

Usage:
  python3 analyze_viral.py --input "https://www.youtube.com/shorts/..." \
      --sku "./listing.md" \
      --out "./ref" \
      --spoken-mode hybrid_ugc --skip-llm
"""
import argparse
import glob
import html
import json
import os
import re
import shutil
import site
import subprocess
import sys
import urllib.error
import urllib.request
import uuid
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))


def find_bin(name):
    """Find executable in PATH, Python userbase/bin, ~/.local/bin, or active venv."""
    found = shutil.which(name)
    if found:
        return found
    candidates = [
        os.path.join(os.path.dirname(sys.executable), name),
        os.path.join(site.getuserbase(), "bin", name),
        os.path.expanduser(f"~/.local/bin/{name}"),
        f"/opt/homebrew/bin/{name}",
        f"/usr/local/bin/{name}",
    ]
    for c in candidates:
        if os.path.exists(c) and os.access(c, os.X_OK):
            return c
    return None


def load_env(work_dir, required=True):
    env = {}
    candidates = [
        os.path.join(work_dir, ".muse.env"),
        os.path.join(os.getcwd(), ".muse.env"),
        os.path.join(os.path.dirname(os.getcwd()), ".muse.env"),
        os.path.join(HERE, ".muse.env"),
    ]
    path = next((p for p in candidates if os.path.exists(p)), None)
    if path:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip()
    for key in ("MUSE_BASE", "MUSE_KEY", "OPENAI_API_KEY", "OPENAI_BASE_URL", "TRANSCRIBE_BASE", "TRANSCRIBE_KEY", "TRANSCRIBE_MODEL"):
        if os.environ.get(key):
            env[key] = os.environ[key].strip()
    if env.get("MUSE_BASE"):
        b = env["MUSE_BASE"].rstrip("/")
        if b.endswith("/v1"):
            b = b[:-3]
        env["MUSE_BASE"] = b
    if required and (not env.get("MUSE_BASE") or not env.get("MUSE_KEY")):
        raise FileNotFoundError("Missing .muse.env (MUSE_BASE / MUSE_KEY)")
    return env


def download_video(url, out_mp4, out_dir, cookies="", cookies_from_browser=""):
    ytdlp = find_bin("yt-dlp")
    if not ytdlp:
        raise RuntimeError(
            "yt-dlp not found. Install via `python3 -m pip install --user yt-dlp` or pass a local .mp4 via --input"
        )
    auth_flags = []
    if cookies:
        auth_flags.extend(["--cookies", cookies])
    elif cookies_from_browser:
        auth_flags.extend(["--cookies-from-browser", cookies_from_browser])

    cmd = [
        ytdlp, *auth_flags,
        "-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b",
        "--merge-output-format", "mp4",
        "-o", out_mp4, url,
    ]
    subprocess.run(cmd, check=True)

    # Best-effort subtitle pull (zero extra dependencies for YouTube/Shorts speech timing)
    sub_prefix = os.path.join(out_dir, "yt_sub")
    sub_cmd = [
        ytdlp, *auth_flags, "--skip-download",
        "--write-subs", "--write-auto-subs",
        "--sub-langs", "en.*,en,zh.*,zh-Hans,zh-Hant",
        "--sub-format", "vtt/srt/best",
        "-o", sub_prefix,
        url,
    ]
    subprocess.run(sub_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    return out_mp4


def probe_duration(mp4_path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4_path],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def build_timeline_sheet(mp4_path, out_dir, interval=1.5, max_frames=20):
    dur = probe_duration(mp4_path)
    step = max(interval, dur / max_frames)
    frames_dir = os.path.join(out_dir, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    stamps = []
    t = 0.2
    while t < dur - 0.1 and len(stamps) < max_frames:
        stamps.append(round(t, 2))
        t += step

    imgs = []
    for idx, ts in enumerate(stamps):
        fp = os.path.join(frames_dir, f"f_{idx:02d}_{ts:.1f}s.png")
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-ss", str(ts), "-i", mp4_path,
             "-update", "1", "-frames:v", "1", fp],
            check=True,
        )
        imgs.append((ts, Image.open(fp)))

    if not imgs:
        return None, dur

    cols = 4
    rows = (len(imgs) + cols - 1) // cols
    tw = 270
    aspect = imgs[0][1].height / max(1, imgs[0][1].width)
    th = int(tw * aspect)
    sheet = Image.new("RGB", (tw * cols, th * rows), (18, 18, 18))
    dr = ImageDraw.Draw(sheet)
    for idx, (ts, im) in enumerate(imgs):
        r, c = divmod(idx, cols)
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (c * tw, r * th))
        dr.rectangle([c * tw + 4, r * th + 4, c * tw + 88, r * th + 26], fill=(0, 0, 0))
        dr.text((c * tw + 10, r * th + 8), f"{ts:.1f}s", fill=(255, 220, 0))

    sheet_path = os.path.join(out_dir, "timeline_sheet.png")
    sheet.save(sheet_path)
    return sheet_path, dur


def _parse_ts(ts_str):
    ts_str = ts_str.strip().replace(",", ".")
    parts = ts_str.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    return float(parts[0])


def parse_vtt_or_srt(path):
    """Parse VTT/SRT and clean YouTube rolling auto-caption duplicates."""
    raw = open(path, encoding="utf-8", errors="replace").read()
    blocks = re.split(r"\r?\n\r?\n+", raw)
    raw_segs = []
    ts_re = re.compile(r"(\d{1,2}:?\d{2}:\d{2}[.,]\d{3})\s*-->\s*(\d{1,2}:?\d{2}:\d{2}[.,]\d{3})")
    for blk in blocks:
        lines = [l.strip() for l in blk.splitlines() if l.strip()]
        if not lines:
            continue
        m = None
        txt_start = 0
        for i, ln in enumerate(lines):
            m = ts_re.search(ln)
            if m:
                txt_start = i + 1
                break
        if not m:
            continue
        start = round(_parse_ts(m.group(1)), 2)
        end = round(_parse_ts(m.group(2)), 2)
        text = " ".join(lines[txt_start:])
        text = re.sub(r"<[^>]+>", "", text)
        text = html.unescape(text)
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            continue
        raw_segs.append({"start": start, "end": end, "text": text})

    # Deduplicate overlapping YouTube rolling captions
    cleaned = []
    for seg in raw_segs:
        if seg["end"] - seg["start"] < 0.08:
            continue
        if cleaned:
            prev = cleaned[-1]
            if seg["text"] == prev["text"]:
                prev["end"] = max(prev["end"], seg["end"])
                continue
            if seg["text"].startswith(prev["text"]):
                delta = seg["text"][len(prev["text"]):].strip()
                if not delta:
                    prev["end"] = max(prev["end"], seg["end"])
                    continue
                seg = {"start": seg["start"], "end": seg["end"], "text": delta}
        cleaned.append(seg)
    return cleaned


def _transcribe_via_api(wav_path, env):
    api_key = env.get("TRANSCRIBE_KEY") or env.get("OPENAI_API_KEY")
    if not api_key:
        return None
    base = (env.get("TRANSCRIBE_BASE") or env.get("OPENAI_BASE_URL") or "https://api.openai.com").rstrip("/")
    if not base.endswith("/v1"):
        base += "/v1"
    model = env.get("TRANSCRIBE_MODEL") or "whisper-1"

    # Compress to 64k mp3 for fast upload
    mp3_tmp = wav_path + ".upload.mp3"
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i", wav_path, "-b:a", "64k", mp3_tmp],
        check=False,
    )
    upload_path = mp3_tmp if os.path.exists(mp3_tmp) else wav_path
    boundary = f"----AgyBoundary{uuid.uuid4().hex}"
    body = bytearray()

    def add_field(name, val):
        body.extend(f"--{boundary}\r\n".encode())
        body.extend(f'Content-Disposition: form-data; name="{name}"\r\n\r\n{val}\r\n'.encode())

    add_field("model", model)
    add_field("response_format", "verbose_json")
    body.extend(f"--{boundary}\r\n".encode())
    fname = os.path.basename(upload_path)
    mime = "audio/mpeg" if upload_path.endswith(".mp3") else "audio/wav"
    body.extend(f'Content-Disposition: form-data; name="file"; filename="{fname}"\r\n'.encode())
    body.extend(f"Content-Type: {mime}\r\n\r\n".encode())
    body.extend(open(upload_path, "rb").read())
    body.extend(f"\r\n--{boundary}--\r\n".encode())

    req = urllib.request.Request(f"{base}/audio/transcriptions", data=bytes(body), method="POST")
    req.add_header("Authorization", f"Bearer {api_key}")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
        segs = []
        for s in data.get("segments") or []:
            t = (s.get("text") or "").strip()
            if t:
                segs.append({"start": round(float(s["start"]), 2), "end": round(float(s["end"]), 2), "text": t})
        if not segs and data.get("text"):
            segs.append({"start": 0.0, "end": 0.0, "text": data["text"].strip()})
        return segs
    except Exception as e:
        print(f"[warn] transcribe API failed: {e}", flush=True)
        return None
    finally:
        if os.path.exists(mp3_tmp):
            os.remove(mp3_tmp)


def transcribe_audio(mp4_path, out_dir, env):
    wav_path = os.path.join(out_dir, "audio.wav")
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i", mp4_path, "-vn",
         "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", wav_path],
        check=False,
    )

    # Tier 1: yt-dlp subtitles (if downloaded alongside video)
    sub_files = sorted(glob.glob(os.path.join(out_dir, "yt_sub*.vtt")) + glob.glob(os.path.join(out_dir, "yt_sub*.srt")))
    # Prefer non-auto / English or Chinese tracks
    for sf in sub_files:
        segs = parse_vtt_or_srt(sf)
        if segs:
            return "yt_subtitles", segs

    if not os.path.exists(wav_path):
        return "no_audio", []

    # Tier 2A: faster-whisper Python package
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("base", device="auto", compute_type="int8")
        it, _info = model.transcribe(wav_path)
        segs = []
        for s in it:
            t = s.text.strip()
            if t:
                segs.append({"start": round(float(s.start), 2), "end": round(float(s.end), 2), "text": t})
        if segs:
            return "faster_whisper", segs
    except Exception:
        pass

    # Tier 2B: whisper CLI
    whisper_cli = find_bin("whisper")
    if whisper_cli:
        subprocess.run(
            [whisper_cli, wav_path, "--model", "base", "--output_format", "json", "--output_dir", out_dir],
            check=False,
        )
        jp = os.path.join(out_dir, "audio.json")
        if os.path.exists(jp):
            data = json.load(open(jp))
            segs = [
                {"start": round(float(s["start"]), 2), "end": round(float(s["end"]), 2), "text": s["text"].strip()}
                for s in (data.get("segments") or []) if s.get("text", "").strip()
            ]
            if segs:
                return "whisper_cli", segs

    # Tier 3: OpenAI-compatible transcription API
    api_segs = _transcribe_via_api(wav_path, env)
    if api_segs:
        return "whisper_api", api_segs

    return "unavailable", []


def _fmt_srt_ts(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = int(round((sec - int(sec)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def analyze_speech_cadence(source, segments, dur):
    full_text = " ".join(s["text"] for s in segments).strip()
    cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", full_text))
    en_words = len(re.findall(r"[A-Za-z0-9']+", full_text))
    is_zh = cjk_chars > en_words
    lang = "zh" if is_zh else ("en" if en_words > 0 else "unknown")

    speech_span = 0.0
    if segments:
        speech_span = max(0.5, sum(max(0.2, s["end"] - s["start"]) for s in segments))
    hook_segs = [s["text"] for s in segments if s["start"] < 3.2]
    hook_text = " ".join(hook_segs).strip()

    wpm = round(en_words / (dur / 60.0), 1) if dur > 0 and en_words > 0 else 0.0
    cps = round(cjk_chars / dur, 2) if dur > 0 and cjk_chars > 0 else 0.0
    has_speech = (en_words >= 4) or (cjk_chars >= 6)

    if not has_speech:
        rec_mode = "visual_only"
    elif dur <= 22 and (wpm >= 110 or cps >= 3.0):
        rec_mode = "hybrid_ugc"
    else:
        rec_mode = "voiceover"

    return {
        "source": source,
        "duration_s": round(dur, 2),
        "has_speech": has_speech,
        "language_guess": lang,
        "en_word_count": en_words,
        "cjk_char_count": cjk_chars,
        "speaking_rate_wpm": wpm,
        "speaking_rate_cps": cps,
        "speech_coverage_ratio": round(min(1.0, speech_span / max(0.5, dur)), 2),
        "hook_0_3s_text": hook_text,
        "recommended_spoken_mode": rec_mode,
        "full_text": full_text,
        "segments": segments,
    }


def write_transcript_outputs(out_dir, analysis):
    jp = os.path.join(out_dir, "transcript.json")
    json.dump(analysis, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    srt_lines = []
    txt_lines = []
    if analysis["segments"]:
        for idx, s in enumerate(analysis["segments"], 1):
            srt_lines.append(f"{idx}\n{_fmt_srt_ts(s['start'])} --> {_fmt_srt_ts(s['end'])}\n{s['text']}\n")
            txt_lines.append(f"[{s['start']:05.2f}s - {s['end']:05.2f}s] {s['text']}")
        header = (
            f"# Source: {analysis['source']} | Lang: {analysis['language_guess']} | "
            f"Dur: {analysis['duration_s']}s | WPM: {analysis['speaking_rate_wpm']} | "
            f"CPS: {analysis['speaking_rate_cps']} | Suggested Mode: {analysis['recommended_spoken_mode']}\n"
            f"# 0-3s Hook: {analysis['hook_0_3s_text'] or '(none)'}\n\n"
        )
        txt_content = header + "\n".join(txt_lines) + "\n"
    else:
        txt_content = (
            f"# Source: {analysis['source']}\n"
            "(未提取到字幕或本地转写：已保留 audio.wav。可选方案：\n"
            " 1) 传入带字幕的 YouTube/Shorts 链接自动提取；\n"
            " 2) 独立 venv 安装 faster-whisper；\n"
            " 3) 配置 OPENAI_API_KEY / TRANSCRIBE_KEY 走 Whisper API；\n"
            " 4) 手动听 audio.wav 补充台词。)\n"
        )

    open(os.path.join(out_dir, "transcript.txt"), "w", encoding="utf-8").write(txt_content)
    if srt_lines:
        open(os.path.join(out_dir, "transcript.srt"), "w", encoding="utf-8").write("\n".join(srt_lines))
    return txt_content


def call_muse_spark(base, key, prompt):
    url = base.rstrip("/") + "/v1/chat/completions"
    payload = {
        "model": "muse-spark",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.4,
    }
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST")
    req.add_header("Authorization", f"Bearer {key}")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=180) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    return data["choices"][0]["message"]["content"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="Video URL or local .mp4 path")
    ap.add_argument("--sku", required=True, help="Path to our SKU listing.md")
    ap.add_argument("--out", required=True, help="Output folder for breakdown & original script")
    ap.add_argument("--notes", default="", help="Optional manual observations / hook / visual notes")
    ap.add_argument(
        "--spoken-mode",
        choices=["auto", "visual_only", "voiceover", "hybrid_ugc", "full_talking_head"],
        default="auto",
        help="Target spoken delivery mode for original script generation",
    )
    ap.add_argument("--cookies", default="", help="Optional Netscape cookies.txt path for yt-dlp")
    ap.add_argument("--cookies-from-browser", default="", help="Optional browser name for yt-dlp (e.g. chrome, safari)")
    ap.add_argument("--skip-llm", action="store_true", help="Only download + extract timeline sheet & transcript")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    env = load_env(args.out, required=not args.skip_llm)

    if args.input.startswith(("http://", "https://")):
        mp4_path = os.path.join(args.out, "reference.mp4")
        print(f"[1/4] Downloading reference video (+ subtitles if any) -> {mp4_path}", flush=True)
        download_video(args.input, mp4_path, args.out, cookies=args.cookies, cookies_from_browser=args.cookies_from_browser)
    else:
        mp4_path = args.input

    print("[2/4] Extracting 1-fps timeline contact sheet...", flush=True)
    sheet_path, dur = build_timeline_sheet(mp4_path, args.out)
    print(f"      duration={dur:.2f}s sheet={sheet_path}", flush=True)

    print("[3/4] Extracting audio, timestamped transcript & spoken pacing...", flush=True)
    source, segments = transcribe_audio(mp4_path, args.out, env)
    analysis = analyze_speech_cadence(source, segments, dur)
    transcript_txt = write_transcript_outputs(args.out, analysis)
    print(
        f"      source={source} has_speech={analysis['has_speech']} "
        f"lang={analysis['language_guess']} wpm={analysis['speaking_rate_wpm']} "
        f"cps={analysis['speaking_rate_cps']} suggested={analysis['recommended_spoken_mode']}",
        flush=True,
    )
    if analysis["hook_0_3s_text"]:
        print(f"      0-3s hook: {analysis['hook_0_3s_text']}", flush=True)

    if args.skip_llm:
        print("Done (--skip-llm). Inspect timeline_sheet.png, transcript.txt and transcript.json.")
        return

    target_mode = analysis["recommended_spoken_mode"] if args.spoken_mode == "auto" else args.spoken_mode
    sku_text = open(args.sku, encoding="utf-8").read()
    print(f"[4/4] Calling muse-spark for viral deconstruction & original script (mode={target_mode})...", flush=True)

    spoken_guidance = {
        "visual_only": "本条采用【纯视觉+短字幕】模式（无需口播人声），聚焦强视觉钩子、开关硬切与短字幕。",
        "voiceover": "本条采用【L1 画外音口播 VO】模式：全程单音色口播旁白 + 画面实演（人物不张嘴对口型），每镜口播词严格控在 2.0–4.2 秒（英文 6–11 词 / 中文 9–18 字），总时长 14–18 秒。",
        "hybrid_ugc": "本条采用【L2 混合口播 UGC】模式（推荐）：S1 0–3s 标记 `lip_sync: true` 由女生正脸面对镜头说出情绪痛点钩子句（≤ 8 个英文词或 ≤ 14 个中文字，确保 ≤ 3.5 秒适配 5s 单镜上限）；S2..Sn 标记 `lip_sync: false` 走同音色画外音 + 镜子/商品真实动作演示，结尾定帧价格与政策 CTA。",
        "full_talking_head": "本条采用【L3 全程对口型口播】模式：全片拆成若干 ≤ 4.2 秒的完整语义句（每镜严格 `lip_sync: true`，每镜只做轻微自然手势避免崩掉商品结构），供单一 TTS 主音轨切段驱动口型并在成片阶段回贴主音轨。",
    }[target_mode]

    prompt = f"""你是一名专精欧美 DTC 独立站 Reels/Shorts 投流的广告创意总监。
请根据以下参考爆款视频的真实信息，完成「爆款拆解」与「原创口播/分镜转写」。

【参考视频信息】
- 来源：{args.input}
- 时长：{dur:.1f} 秒
- 目标口播模式：{target_mode}（{spoken_guidance}）
- 语速诊断：语言={analysis['language_guess']}，英文 WPM={analysis['speaking_rate_wpm']}，中文字/秒={analysis['speaking_rate_cps']}
- 0–3s 原片口播钩子：{analysis['hook_0_3s_text'] or "（无/待对照音频核实）"}
- 时间轴转写台词：
{transcript_txt}
- 补充画面观察：{args.notes or "（请结合台词与 timeline_sheet.png 核实画面动作）"}

【我方独立站商品真实资料（所有宣称必须严格出自这里，禁止编造任何未验证参数）】
{sku_text}

【输出要求（Markdown）】
1. **爆款拆解（7 维）**：
   - 呈现形式（纯视觉 / L1 画外音 VO / L2 混合口播 UGC / L3 全程口播）
   - 开头 0–3s 视觉 + 口播双钩子
   - 核心情绪痛点与反转爽点
   - 逐拍时间轴结构表（时间 | 画面动作 | 原片口播/字幕 | 转场/音效）
   - 口播语速与停顿节奏分析（每拍词数、句式特征）
   - 爆火/高转化底层归因与 AI 复刻防穿帮要点
   - 去品牌化通用公式
2. **原创投流口播脚本（严格适配 Audio-First 单母带产线：`build_voiceover.py` → `run_muse.py` → `assemble_video.py`）**：
   - 严守“只借结构与情绪曲线，不抄原台词和构图”，每条宣称附官网 `claims_basis`；
   - 拆成 4–6 个单一动作分镜，明确每镜字段：`shot_id` | `lip_sync (true/false)` | `spoken_text（精确控字数，≤ 4.2s）` | `subtitle_chunks（每屏 3–5 英文词或 8–12 中文字）` | `visual_action` | `transition（hard/black/flash）` | `sfx（click/glow/slide/whoosh/none）` | `claims_basis`。
"""
    md = call_muse_spark(env["MUSE_BASE"], env["MUSE_KEY"], prompt)
    out_md = os.path.join(args.out, "viral_breakdown_and_script.md")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"DONE -> {out_md}", flush=True)


if __name__ == "__main__":
    main()
