#!/usr/bin/env python3
"""Audio-First Single-Master Voiceover Builder for viral-product-video.

Implements the Audio-First pipeline for L1 (voiceover), L2 (hybrid_ugc), and L3 (full_talking_head):
  1) Reads spoken lines per shot from shots.json (or standalone voiceover.json)
  2) Synthesizes every spoken line using a single consistent voice via:
       - edge       : Microsoft Edge neural TTS (free, great EN/ZH voices; requires edge-tts)
       - openai     : OpenAI-compatible /v1/audio/speech (gpt-4o-mini-tts / tts-1-hd)
       - elevenlabs : ElevenLabs /v1/text-to-speech/{voice_id} (highest US/EU UGC realism)
       - local      : Pre-recorded human creator audio per shot (shot["audio_file"])
       - macos_say  : Offline macOS `say` fallback (preview/timing smoke test only)
  3) Trims leading/trailing dead air without cutting mid-sentence pauses, normalizes to -16 LUFS
  4) Measures exact spoken duration per shot and flags any lip_sync shot exceeding model limit (e.g. 4.6s)
  5) Concatenates one seamless master track (assets/vo/master_vo.wav) with natural breath gaps,
     generates per-shot lip-sync audio clips (assets/vo/<sid>_lipsync.mp3), exact subtitle cues
     (assets/vo/vo_subtitles.srt), and assets/vo/vo_manifest.json
  6) Optionally syncs lip_sync audio paths back into shots.json (--sync-shots) for run_muse.py

Usage (from campaign directory):
  python3 build_voiceover.py --doc shots.json --sync-shots
  python3 build_voiceover.py --doc shots.json --provider openai --voice coral --sync-shots
"""
import argparse
import json
import os
import re
import shutil
import site
import subprocess
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))

DEFAULT_VOICES = {
    "edge": {
        "en": "en-US-AvaMultilingualNeural",
        "zh": "zh-CN-XiaoxiaoNeural",
    },
    "openai": {
        "en": "coral",
        "zh": "nova",
    },
    "elevenlabs": {
        # Rachel (classic US warm female); override with your own voice_id in shots.json
        "en": "21m00Tcm4TlvDq8ikWAM",
        "zh": "21m00Tcm4TlvDq8ikWAM",
    },
    "macos_say": {
        "en": "Samantha",
        "zh": "Tingting",
    },
}


def find_bin(name, extra_dirs=None):
    found = shutil.which(name)
    if found:
        return found
    candidates = []
    for d in (extra_dirs or []):
        if d:
            candidates.append(os.path.join(d, name))
    candidates.extend([
        os.path.join(os.getcwd(), ".venv", "bin", name),
        os.path.join(os.path.dirname(sys.executable), name),
        os.path.join(site.getuserbase(), "bin", name),
        os.path.expanduser(f"~/.local/bin/{name}"),
        f"/opt/homebrew/bin/{name}",
        f"/usr/local/bin/{name}",
    ])
    for c in candidates:
        if os.path.exists(c) and os.access(c, os.X_OK):
            return c
    return None


def load_env(cwd):
    env = {}
    for p in (
        os.path.join(cwd, ".muse.env"),
        os.path.join(cwd, ".env"),
        os.path.join(HERE, ".muse.env"),
    ):
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        env[k.strip()] = v.strip()
    for k in ("OPENAI_API_KEY", "OPENAI_BASE_URL", "ELEVENLABS_API_KEY", "TTS_API_KEY", "TTS_BASE_URL"):
        if os.environ.get(k):
            env[k] = os.environ[k].strip()
    return env


def probe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def guess_lang(texts):
    joined = " ".join(texts)
    cjk = len(re.findall(r"[\u4e00-\u9fff]", joined))
    lat = len(re.findall(r"[A-Za-z]", joined))
    return "zh" if cjk > lat else "en"


def synth_edge(text, out_raw, voice, rate="+0%", pitch="+0Hz", edge_bin=None):
    # Prefer CLI (handles async loop cleanly across Python environments / venvs)
    cli = edge_bin or find_bin("edge-tts")
    if cli:
        cmd = [
            cli,
            "--voice", voice,
            f"--rate={rate}",
            f"--pitch={pitch}",
            "--text", text,
            "--write-media", out_raw,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0 and os.path.exists(out_raw) and os.path.getsize(out_raw) > 200:
            return
        raise RuntimeError(f"edge-tts CLI failed: {res.stderr.strip() or res.stdout.strip()}")

    # Fallback to Python edge_tts module in current interpreter
    try:
        import asyncio
        import edge_tts

        async def _run():
            comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
            await comm.save(out_raw)

        asyncio.run(_run())
        return
    except ImportError as exc:
        raise RuntimeError(
            "edge-tts not found. Create a venv and install it (`python3 -m venv .venv && .venv/bin/pip install edge-tts`) "
            "or pass --provider openai / elevenlabs / local / macos_say."
        ) from exc


def synth_openai(text, out_raw, voice, cfg, env):
    api_key = env.get("TTS_API_KEY") or env.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing OPENAI_API_KEY (or TTS_API_KEY) in environment or .muse.env")
    base = (env.get("TTS_BASE_URL") or env.get("OPENAI_BASE_URL") or "https://api.openai.com").rstrip("/")
    if not base.endswith("/v1"):
        base += "/v1"
    model = cfg.get("model") or "gpt-4o-mini-tts"
    payload = {
        "model": model,
        "voice": voice,
        "input": text,
        "response_format": "mp3",
    }
    if cfg.get("speed") is not None:
        payload["speed"] = float(cfg["speed"])
    if cfg.get("instructions") and "4o" in model:
        payload["instructions"] = cfg["instructions"]

    req = urllib.request.Request(
        f"{base}/audio/speech",
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
    )
    req.add_header("Authorization", f"Bearer {api_key}")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            with open(out_raw, "wb") as f:
                f.write(resp.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"OpenAI TTS HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:400]}") from e


def synth_elevenlabs(text, out_raw, voice_id, cfg, env):
    api_key = env.get("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("Missing ELEVENLABS_API_KEY in environment or .muse.env")
    payload = {
        "text": text,
        "model_id": cfg.get("model") or "eleven_multilingual_v2",
        "voice_settings": {
            "stability": float(cfg.get("stability", 0.45)),
            "similarity_boost": float(cfg.get("similarity_boost", 0.78)),
            "style": float(cfg.get("style", 0.25)),
            "use_speaker_boost": True,
        },
    }
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
    )
    req.add_header("xi-api-key", api_key)
    req.add_header("Accept", "audio/mpeg")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            with open(out_raw, "wb") as f:
                f.write(resp.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"ElevenLabs HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:400]}") from e


def synth_macos_say(text, out_raw, voice, cfg):
    say_bin = find_bin("say")
    if not say_bin:
        raise RuntimeError("macOS `say` not available on this OS")
    aiff = out_raw + ".aiff"
    cmd = [say_bin, "-v", voice, "-o", aiff]
    if cfg.get("say_rate"):
        cmd.extend(["-r", str(cfg["say_rate"])])
    cmd.append(text)
    subprocess.run(cmd, check=True)
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i", aiff, "-ar", "48000", "-ac", "2", out_raw],
        check=True,
    )
    if os.path.exists(aiff):
        os.remove(aiff)


def master_segment(raw_in, out_wav, out_mp3, target_lufs=-16):
    """Trim ONLY leading/trailing silence (preserving mid-sentence pauses) and normalize loudness."""
    af = (
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-45dB,"
        "areverse,"
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-45dB,"
        "areverse,"
        f"loudnorm=I={target_lufs}:TP=-1.5:LRA=9,"
        "aresample=48000"
    )
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i", raw_in, "-af", af,
         "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", out_wav],
        check=True,
    )
    # Guard against accidental over-trim if very quiet audio
    if probe_duration(out_wav) < 0.15:
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-i", raw_in,
             "-af", f"loudnorm=I={target_lufs}:TP=-1.5:LRA=9,aresample=48000",
             "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", out_wav],
            check=True,
        )
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i", out_wav, "-b:a", "128k", out_mp3],
        check=True,
    )


def make_silence_wav(dur_s, out_wav):
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi",
         "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{max(0.02, dur_s):.3f}",
         "-c:a", "pcm_s16le", out_wav],
        check=True,
    )


def pad_wav(in_wav, out_wav, lead_ms, tail_ms):
    lead_s = max(0.0, lead_ms / 1000.0)
    tail_s = max(0.0, tail_ms / 1000.0)
    parts = []
    tmp_files = []
    if lead_s > 0.005:
        p = out_wav + ".lead.wav"
        make_silence_wav(lead_s, p)
        parts.append(p)
        tmp_files.append(p)
    parts.append(in_wav)
    if tail_s > 0.005:
        p = out_wav + ".tail.wav"
        make_silence_wav(tail_s, p)
        parts.append(p)
        tmp_files.append(p)

    if len(parts) == 1:
        shutil.copyfile(in_wav, out_wav)
    else:
        concat_list = out_wav + ".txt"
        with open(concat_list, "w", encoding="utf-8") as f:
            for p in parts:
                f.write(f"file '{os.path.abspath(p)}'\n")
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
             "-i", concat_list, "-c:a", "pcm_s16le", out_wav],
            check=True,
        )
        os.remove(concat_list)
    for t in tmp_files:
        if os.path.exists(t):
            os.remove(t)


def auto_chunk_subtitles(text, lang="en"):
    """Split spoken line into readable mobile Reels/Shorts subtitle bursts."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    if lang == "zh":
        # Split on Chinese punctuation first, then max 11 chars per chunk
        pieces = [p.strip() for p in re.split(r"[，。！？；、]+", text) if p.strip()]
        chunks = []
        for p in pieces:
            while len(p) > 12:
                chunks.append(p[:11])
                p = p[11:]
            if p:
                chunks.append(p)
        return chunks

    # English: split by clauses, then max 5 words per chunk
    clauses = [c.strip() for c in re.split(r"(?<=[,;—–.!?])\s+", text) if c.strip()]
    chunks = []
    for cl in clauses:
        words = cl.split()
        while len(words) > 5:
            # Avoid leaving a single orphan word
            take = 4 if len(words) in (6, 7) else 5
            chunks.append(" ".join(words[:take]))
            words = words[take:]
        if words:
            chunks.append(" ".join(words))
    return chunks


def schedule_subtitle_chunks(chunks, start_s, end_s):
    if not chunks:
        return []
    span = max(0.2, end_s - start_s)
    weights = [max(2, len(re.sub(r"\s+", "", c))) for c in chunks]
    tot = sum(weights)
    out = []
    cur = start_s
    for idx, (c, w) in enumerate(zip(chunks, weights)):
        nxt = end_s if idx == len(chunks) - 1 else round(cur + span * (w / tot), 3)
        out.append({"start_s": round(cur, 3), "end_s": round(nxt, 3), "text": c})
        cur = nxt
    return out


def _fmt_srt_ts(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = int(round((sec - int(sec)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", default="shots.json", help="Path to shots.json (containing voiceover + shots)")
    ap.add_argument("--provider", default="", help="Override TTS provider: edge|openai|elevenlabs|local|macos_say")
    ap.add_argument("--voice", default="", help="Override voice name or ElevenLabs voice_id")
    ap.add_argument("--rate", default="", help="Override speech rate for edge-tts (e.g. +6%%)")
    ap.add_argument("--edge-bin", default="", help="Explicit path to edge-tts binary if inside a custom venv")
    ap.add_argument("--sync-shots", action="store_true", help="Write lip_sync audio paths & durations back into shots.json")
    args = ap.parse_args()

    cwd = os.getcwd()
    doc_path = os.path.join(cwd, args.doc) if not os.path.isabs(args.doc) else args.doc
    doc = json.load(open(doc_path, encoding="utf-8"))
    env = load_env(cwd)

    vo_cfg = dict(doc.get("voiceover") or {})
    spoken_mode = doc.get("spoken_mode") or ("hybrid_ugc" if any(s.get("lip_sync") for s in doc.get("shots", [])) else "voiceover")
    shots = doc.get("shots") or []

    all_texts = [s.get("spoken_text", "").strip() for s in shots if s.get("spoken_text", "").strip()]
    if not all_texts:
        print("No `spoken_text` found in shots.json. Nothing to synthesize (visual_only mode).")
        return

    lang = vo_cfg.get("language") or guess_lang(all_texts)
    provider = (args.provider or vo_cfg.get("provider") or "edge").lower()
    voice = args.voice or vo_cfg.get("voice") or DEFAULT_VOICES.get(provider, {}).get(lang, "")
    rate = args.rate or vo_cfg.get("rate") or "+4%"
    pitch = vo_cfg.get("pitch") or "+0Hz"
    gap_ms = int(vo_cfg.get("gap_ms", 140))
    lead_in_ms = int(vo_cfg.get("lead_in_ms", 80))
    tail_pad_ms = int(vo_cfg.get("tail_pad_ms", 180))
    target_lufs = float(vo_cfg.get("target_lufs", -16))

    vo_dir = os.path.join(cwd, "assets", "vo")
    os.makedirs(vo_dir, exist_ok=True)

    print(f"[VO] mode={spoken_mode} provider={provider} lang={lang} voice={voice} rate={rate}", flush=True)
    if provider == "macos_say":
        print("[WARN] macos_say is offline preview-only; switch to edge / openai / elevenlabs for real ad delivery!", flush=True)

    timeline_wavs = []
    manifest_shots = []
    all_subs = []
    warnings = []
    cursor_s = 0.0

    for idx, s in enumerate(shots):
        sid = s["id"]
        text = (s.get("spoken_text") or "").strip()
        lip_sync = bool(s.get("lip_sync", False))
        model_max_dur = float(s.get("duration", 5))
        safe_limit = round(model_max_dur - 0.35, 2)

        slot_lead_ms = int(s.get("lead_in_ms", lead_in_ms if text else 0))
        slot_tail_ms = int(s.get("tail_pad_ms", tail_pad_ms if idx == len(shots) - 1 else gap_ms))

        if text:
            raw_ext = ".wav" if provider == "macos_say" else ".mp3"
            raw_path = os.path.join(vo_dir, f"{sid}_raw{raw_ext}")
            seg_wav = os.path.join(vo_dir, f"{sid}.wav")
            seg_mp3 = os.path.join(vo_dir, f"{sid}.mp3")

            if provider == "local" or s.get("audio_file"):
                src_audio = os.path.join(cwd, s["audio_file"])
                if not os.path.exists(src_audio):
                    raise FileNotFoundError(f"[{sid}] Missing local audio_file: {src_audio}")
                raw_path = src_audio
            elif provider == "edge":
                synth_edge(text, raw_path, voice=voice, rate=rate, pitch=pitch, edge_bin=args.edge_bin or None)
            elif provider == "openai":
                synth_openai(text, raw_path, voice=voice, cfg=vo_cfg, env=env)
            elif provider == "elevenlabs":
                synth_elevenlabs(text, raw_path, voice_id=voice, cfg=vo_cfg, env=env)
            elif provider == "macos_say":
                synth_macos_say(text, raw_path, voice=voice, cfg=vo_cfg)
            else:
                raise ValueError(f"Unsupported TTS provider: {provider}")

            master_segment(raw_path, seg_wav, seg_mp3, target_lufs=target_lufs)
            speech_dur = round(probe_duration(seg_wav), 3)

            # Slot audio padded with lead-in and post-gap so timeline matches video cuts seamlessly
            slot_wav = os.path.join(vo_dir, f"{sid}_slot.wav")
            pad_wav(seg_wav, slot_wav, slot_lead_ms, slot_tail_ms)
            slot_dur = round(probe_duration(slot_wav), 3)
            timeline_wavs.append(slot_wav)

            lip_sync_rel = None
            if lip_sync:
                ls_mp3 = os.path.join(vo_dir, f"{sid}_lipsync.mp3")
                subprocess.run(
                    ["ffmpeg", "-loglevel", "error", "-y", "-i", slot_wav, "-b:a", "128k", ls_mp3],
                    check=True,
                )
                lip_sync_rel = os.path.relpath(ls_mp3, cwd).replace("\\", "/")
                if slot_dur > safe_limit:
                    msg = (
                        f"[{sid}] LIP-SYNC OVERFLOW: slot_dur={slot_dur:.2f}s exceeds safe limit {safe_limit:.2f}s "
                        f"(model duration={model_max_dur:.0f}s). Shorten spoken_text or speed up rate!"
                    )
                    warnings.append(msg)
                    print(f"[WARN] {msg}", flush=True)
            elif slot_dur > model_max_dur - 0.1:
                msg = (
                    f"[{sid}] VO slot_dur={slot_dur:.2f}s is close to/above single-shot duration {model_max_dur:.0f}s; "
                    "consider splitting into 2 B-roll shots or shortening copy."
                )
                warnings.append(msg)
                print(f"[WARN] {msg}", flush=True)

            speech_start_s = round(cursor_s + slot_lead_ms / 1000.0, 3)
            speech_end_s = round(speech_start_s + speech_dur, 3)
            chunks = s.get("subtitle_chunks") or auto_chunk_subtitles(text, lang=lang)
            scheduled_chunks = schedule_subtitle_chunks(chunks, speech_start_s, speech_end_s)
            all_subs.extend(scheduled_chunks)

            rec = {
                "id": sid,
                "lip_sync": lip_sync,
                "spoken_text": text,
                "speech_duration_s": speech_dur,
                "slot_duration_s": slot_dur,
                "start_s": round(cursor_s, 3),
                "end_s": round(cursor_s + slot_dur, 3),
                "speech_start_s": speech_start_s,
                "speech_end_s": speech_end_s,
                "audio_wav": os.path.relpath(seg_wav, cwd).replace("\\", "/"),
                "audio_mp3": os.path.relpath(seg_mp3, cwd).replace("\\", "/"),
                "lip_sync_audio": lip_sync_rel,
                "subtitle_chunks": scheduled_chunks,
            }
            print(
                f"  [{sid}] {'LIP-SYNC' if lip_sync else 'VO      '} | "
                f"speech={speech_dur:.2f}s slot={slot_dur:.2f}s | "
                f"[{rec['start_s']:05.2f}s..{rec['end_s']:05.2f}s] | {text}",
                flush=True,
            )
            cursor_s = round(cursor_s + slot_dur, 3)
        else:
            # Silent / visual-only beat (e.g. ending CTA hold)
            silent_dur = float(s.get("silent_duration") or s.get("target_duration") or 2.4)
            slot_wav = os.path.join(vo_dir, f"{sid}_slot.wav")
            make_silence_wav(silent_dur, slot_wav)
            timeline_wavs.append(slot_wav)
            rec = {
                "id": sid,
                "lip_sync": False,
                "spoken_text": "",
                "speech_duration_s": 0.0,
                "slot_duration_s": round(silent_dur, 3),
                "start_s": round(cursor_s, 3),
                "end_s": round(cursor_s + silent_dur, 3),
                "speech_start_s": None,
                "speech_end_s": None,
                "audio_wav": None,
                "audio_mp3": None,
                "lip_sync_audio": None,
                "subtitle_chunks": [],
            }
            print(
                f"  [{sid}] SILENT   | slot={silent_dur:.2f}s | [{rec['start_s']:05.2f}s..{rec['end_s']:05.2f}s]",
                flush=True,
            )
            cursor_s = round(cursor_s + silent_dur, 3)

        manifest_shots.append(rec)

        if args.sync_shots:
            s["expected_duration"] = rec["slot_duration_s"]
            if rec["lip_sync_audio"]:
                s["audio"] = rec["lip_sync_audio"]
            elif "audio" in s and not s.get("keep_custom_audio"):
                s.pop("audio", None)

    # Concatenate seamless single-master voiceover track
    master_wav = os.path.join(vo_dir, "master_vo.wav")
    master_mp3 = os.path.join(vo_dir, "master_vo.mp3")
    concat_txt = os.path.join(vo_dir, "_concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for w in timeline_wavs:
            f.write(f"file '{os.path.abspath(w)}'\n")
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
         "-i", concat_txt, "-c:a", "pcm_s16le", master_wav],
        check=True,
    )
    os.remove(concat_txt)
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i", master_wav, "-b:a", "192k", master_mp3],
        check=True,
    )
    total_dur = round(probe_duration(master_wav), 3)

    # Write SRT
    srt_path = os.path.join(vo_dir, "vo_subtitles.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for i, c in enumerate(all_subs, 1):
            f.write(f"{i}\n{_fmt_srt_ts(c['start_s'])} --> {_fmt_srt_ts(c['end_s'])}\n{c['text']}\n\n")

    manifest = {
        "spoken_mode": spoken_mode,
        "provider": provider,
        "preview_only": provider == "macos_say",
        "language": lang,
        "voice": voice,
        "rate": rate,
        "target_lufs": target_lufs,
        "total_duration_s": total_dur,
        "master_wav": os.path.relpath(master_wav, cwd).replace("\\", "/"),
        "master_mp3": os.path.relpath(master_mp3, cwd).replace("\\", "/"),
        "srt": os.path.relpath(srt_path, cwd).replace("\\", "/"),
        "warnings": warnings,
        "shots": manifest_shots,
        "subtitles": all_subs,
    }
    manifest_path = os.path.join(vo_dir, "vo_manifest.json")
    json.dump(manifest, open(manifest_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    if args.sync_shots:
        json.dump(doc, open(doc_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"[SYNC] Updated {doc_path} with lip_sync audio bindings & expected_duration.", flush=True)

    print(f"[DONE] master_vo={master_wav} ({total_dur:.2f}s) manifest={manifest_path}", flush=True)
    if warnings:
        print(f"[!] {len(warnings)} timing warning(s) detected — review before generating video shots.", flush=True)


if __name__ == "__main__":
    main()
