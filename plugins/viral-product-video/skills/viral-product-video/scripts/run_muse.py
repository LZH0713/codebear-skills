#!/usr/bin/env python3
"""Muse2API pipeline runner: generates multi-reference keyframes (muse-image)
and image-to-video / audio-driven lip-sync shots (muse-video) with concurrency control,
retry, dry-run validation, and QA frame extraction.

Usage (from a campaign directory containing shots.json & .muse.env):
  python3 run_muse.py --stage keyframes --ids all --workers 2
  python3 run_muse.py --stage videos    --lip-sync-only --tag pilot
  python3 run_muse.py --stage videos    --ids all --workers 2 --tag v1
  python3 run_muse.py --stage videos    --ids all --dry-run

.muse.env format (gitignored):
  MUSE_BASE=http://<your-muse2api-host>:18610
  MUSE_KEY=m2a_...
"""
import argparse
import base64
import concurrent.futures
import json
import mimetypes
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DONE_STATES = {"completed", "succeeded", "done"}
FAIL_STATES = {"failed", "error", "cancelled"}


def load_env(required=True):
    env = {}
    candidates = [
        os.path.join(os.getcwd(), ".muse.env"),
        os.path.join(HERE, ".muse.env"),
    ]
    path = next((p for p in candidates if os.path.exists(p)), None)
    if path:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip()
    for k in ("MUSE_BASE", "MUSE_KEY"):
        if os.environ.get(k):
            env[k] = os.environ[k].strip()
    if env.get("MUSE_BASE"):
        b = env["MUSE_BASE"].rstrip("/")
        if b.endswith("/v1"):
            b = b[:-3]
        env["MUSE_BASE"] = b
    if required and (not env.get("MUSE_BASE") or not env.get("MUSE_KEY")):
        raise FileNotFoundError("Missing .muse.env (need MUSE_BASE and MUSE_KEY)")
    return env


def api_req(method, url, key, payload=None, timeout=180):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    r = urllib.request.Request(url, data=data, method=method)
    r.add_header("Authorization", f"Bearer {key}")
    if data is not None:
        r.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:800]
        return e.code, {"_error_body": body}
    except Exception as e:
        return 0, {"_error_body": str(e)}


def resolve_url(url, base):
    if not url:
        return ""
    if url.startswith("/"):
        return base.rstrip("/") + url
    if "://127.0.0.1" in url or "://localhost" in url:
        rest = url.split("://", 1)[1]
        return base.rstrip("/") + "/" + rest.split("/", 1)[1]
    return url


def download_file(url, dst, key=None, retries=3):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            r = urllib.request.Request(url)
            if key and "/v1/media/" not in url:
                r.add_header("Authorization", f"Bearer {key}")
            with urllib.request.urlopen(r, timeout=240) as resp, open(dst, "wb") as f:
                while True:
                    chunk = resp.read(1 << 16)
                    if not chunk:
                        break
                    f.write(chunk)
            return
        except Exception as e:
            last_err = e
            time.sleep(2 * attempt)
    raise last_err


def file_to_data_uri(path):
    mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
    if path.lower().endswith(".mp3"):
        mime = "audio/mpeg"
    elif path.lower().endswith(".wav"):
        mime = "audio/wav"
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def save_as_png(src_bytes_path, dst_png_path):
    from PIL import Image
    im = Image.open(src_bytes_path)
    im.save(dst_png_path, format="PNG")
    if src_bytes_path != dst_png_path and os.path.exists(src_bytes_path):
        os.remove(src_bytes_path)


def probe_video_streams(mp4_path):
    try:
        info = json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
             "-of", "json", mp4_path],
            capture_output=True, text=True, check=True,
        ).stdout)
        has_audio = any(s.get("codec_type") == "audio" for s in info.get("streams", []))
        dur = round(float(info.get("format", {}).get("duration") or 0.0), 2)
        return dur, has_audio
    except Exception:
        return 0.0, False


def extract_qa_frames(mp4_path, qa_dir, shot_id, lip_sync=False):
    os.makedirs(qa_dir, exist_ok=True)
    stamps = ("0.3", "1.0", "1.8", "2.6", "3.4", "4.2") if lip_sync else ("0.5", "2.5", "4.5")
    for ts in stamps:
        out_png = os.path.join(qa_dir, f"{shot_id}_{ts}s.png")
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-ss", ts, "-i", mp4_path,
             "-update", "1", "-frames:v", "1", out_png],
            check=False,
        )


def poll_task(base, key, poll_path, label, timeout_s=600):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        time.sleep(6)
        st_code, resp = api_req("GET", f"{base}{poll_path}", key, timeout=60)
        st = (resp.get("status") or "").lower()
        if st in DONE_STATES:
            url = (
                (resp.get("result") or {}).get("url")
                or (resp.get("video") or {}).get("url")
                or resp.get("url")
                or ((resp.get("data") or [{}])[0].get("url") if isinstance(resp.get("data"), list) else None)
            )
            if url:
                return True, resolve_url(url, base), resp
            return False, f"completed without url: {resp}", resp
        if st in FAIL_STATES:
            return False, resp.get("error") or resp.get("_error_body") or str(resp), resp
        print(f"[{label}] status={st or st_code} progress={resp.get('progress')}", flush=True)
    return False, "timeout", {}


def resolve_shot_audio(shot, cwd):
    """Resolve audio file for lip-sync or audio-driven video shot."""
    sid = shot["id"]
    if shot.get("audio"):
        p = os.path.join(cwd, shot["audio"])
        if os.path.exists(p):
            return p, shot["audio"]
        return None, f"Missing configured audio: {p}"
    if shot.get("lip_sync") and not shot.get("prompt_speech_only"):
        for cand in (f"assets/vo/{sid}_lipsync.mp3", f"assets/vo/{sid}.mp3", f"assets/vo/{sid}.wav"):
            p = os.path.join(cwd, cand)
            if os.path.exists(p):
                return p, cand
        return None, f"lip_sync=true on {sid} but no assets/vo/{sid}_lipsync.mp3 found (run build_voiceover.py --sync-shots first)"
    return None, None


def run_keyframe(kf, base, key, cwd, retries=2, dry_run=False):
    kid = kf["id"]
    out_png = os.path.join(cwd, "assets", "keyframes", f"{kid}.png")
    payload = {
        "model": "muse-image",
        "prompt": kf["prompt"],
        "size": kf.get("size", "9:16"),
        "aspect_ratio": kf.get("size", "9:16"),
        "response_format": "url",
        "async": True,
    }
    refs = kf.get("ref_images") or []
    if refs:
        uris = []
        for rp in refs:
            full = os.path.join(cwd, rp)
            if not os.path.exists(full):
                return {"id": kid, "status": "missing_ref", "error": f"Missing {full}"}
            if not dry_run:
                uris.append(file_to_data_uri(full))
            else:
                uris.append(f"<file:{rp}>")
        if len(uris) == 1:
            payload["image"] = uris[0]
        else:
            payload["images"] = uris

    if dry_run:
        print(f"[DRY-RUN][{kid}] refs={refs} size={payload['size']} prompt_len={len(payload['prompt'])}", flush=True)
        return {"id": kid, "status": "dry_run_ok", "refs": refs}

    for attempt in range(1, retries + 2):
        print(f"[{kid}] keyframe submit attempt {attempt}...", flush=True)
        code, resp = api_req("POST", f"{base}/v1/images/generations", key, payload, timeout=240)
        url = None
        if code in (200, 201, 202) and isinstance(resp.get("data"), list) and resp["data"]:
            url = resolve_url(resp["data"][0].get("url", ""), base)
        elif code in (200, 201, 202) and (resp.get("id") or resp.get("task_id")):
            tid = resp.get("id") or resp.get("task_id")
            ok, res, _ = poll_task(base, key, f"/v1/images/tasks/{tid}", kid, timeout_s=360)
            if ok:
                url = res
            else:
                print(f"[{kid}] attempt {attempt} failed: {res}", flush=True)
                continue
        else:
            print(f"[{kid}] attempt {attempt} http={code} err={resp}", flush=True)
            continue

        if url:
            tmp_raw = out_png + ".raw"
            download_file(url, tmp_raw, key)
            save_as_png(tmp_raw, out_png)
            print(f"[{kid}] DONE -> {out_png}", flush=True)
            return {"id": kid, "status": "done", "file": out_png, "url": url}

    return {"id": kid, "status": "failed"}


def run_video_shot(shot, base, key, cwd, outdir, retries=2, dry_run=False):
    sid = shot["id"]
    lip_sync = bool(shot.get("lip_sync", False))
    kf_path = os.path.join(cwd, shot["keyframe"])
    if not os.path.exists(kf_path):
        return {"id": sid, "status": "missing_keyframe", "error": f"Missing {kf_path}"}

    audio_abs, audio_info = resolve_shot_audio(shot, cwd)
    if lip_sync and not audio_abs and audio_info:
        return {"id": sid, "status": "missing_audio", "error": audio_info}

    prompt = shot["prompt"]
    if lip_sync and shot.get("spoken_text") and "speak" not in prompt.lower() and "lip" not in prompt.lower():
        prompt = (
            f"{prompt.rstrip('. ')}. Natural face-to-camera delivery with realistic subtle lip movement "
            f"and expressive eyes matching the driven voice track."
        )

    payload = {
        "model": shot.get("model", "muse-video"),
        "prompt": prompt,
        "duration": shot.get("duration", 5),
        "size": shot.get("size", "9:16"),
        "aspect_ratio": shot.get("aspect_ratio", "9:16"),
        "image": f"<file:{shot['keyframe']}>" if dry_run else file_to_data_uri(kf_path),
    }
    if shot.get("extra_images"):
        extras = []
        for p in shot["extra_images"]:
            ep = os.path.join(cwd, p)
            if not os.path.exists(ep):
                return {"id": sid, "status": "missing_extra_image", "error": f"Missing {ep}"}
            extras.append(f"<file:{p}>" if dry_run else file_to_data_uri(ep))
        payload["images"] = [payload.pop("image")] + extras
    if audio_abs:
        payload["audios"] = [f"<audio:{audio_info}>" if dry_run else file_to_data_uri(audio_abs)]

    if dry_run:
        print(
            f"[DRY-RUN][{sid}] lip_sync={lip_sync} dur={payload['duration']}s "
            f"kf={shot['keyframe']} audio={audio_info or 'none'}",
            flush=True,
        )
        return {"id": sid, "status": "dry_run_ok", "lip_sync": lip_sync, "audio": audio_info}

    for attempt in range(1, retries + 2):
        print(f"[{sid}] video submit attempt {attempt} (lip_sync={lip_sync}, audio={audio_info or 'none'})...", flush=True)
        code, resp = api_req("POST", f"{base}/v1/videos", key, payload, timeout=120)
        tid = resp.get("id") or resp.get("task_id") or resp.get("request_id")
        if code not in (200, 201, 202) or not tid:
            print(f"[{sid}] attempt {attempt} submit http={code} err={resp}", flush=True)
            time.sleep(5)
            continue

        ok, res, meta = poll_task(base, key, f"/v1/videos/{tid}", sid, timeout_s=600)
        if ok:
            mp4_path = os.path.join(outdir, f"{sid}.mp4")
            download_file(res, mp4_path, key)
            extract_qa_frames(mp4_path, os.path.join(outdir, "qa"), sid, lip_sync=lip_sync)
            dur, has_audio = probe_video_streams(mp4_path)
            print(f"[{sid}] DONE -> {mp4_path} (dur={dur}s, has_audio={has_audio})", flush=True)
            return {
                "id": sid, "status": "done", "task_id": tid, "file": mp4_path, "url": res,
                "lip_sync": lip_sync, "driven_audio": audio_info, "duration_s": dur, "has_audio": has_audio,
            }
        print(f"[{sid}] attempt {attempt} failed: {res}", flush=True)

    return {"id": sid, "status": "failed", "lip_sync": lip_sync}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["keyframes", "videos"], required=True)
    ap.add_argument("--ids", default="all", help="Comma-separated IDs or 'all'")
    ap.add_argument("--doc", default="shots.json")
    ap.add_argument("--tag", default="v1")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--lip-sync-only", action="store_true", help="Only run shots with lip_sync=true (pilot check)")
    ap.add_argument("--dry-run", action="store_true", help="Validate files, audio bindings and payloads without API calls")
    args = ap.parse_args()

    cwd = os.getcwd()
    env = load_env(required=not args.dry_run)
    base = (env.get("MUSE_BASE") or "http://dry-run").rstrip("/")
    key = env.get("MUSE_KEY") or "dry-run"
    doc = json.load(open(os.path.join(cwd, args.doc), encoding="utf-8"))

    want = None if args.ids == "all" else {x.strip() for x in args.ids.split(",")}

    if args.stage == "keyframes":
        items = [k for k in doc["keyframes"] if want is None or k["id"] in want]
        results = []
        if args.workers > 1 and len(items) > 1 and not args.dry_run:
            with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
                futs = [pool.submit(run_keyframe, kf, base, key, cwd, args.retries, args.dry_run) for kf in items]
                for f in concurrent.futures.as_completed(futs):
                    results.append(f.result())
        else:
            for kf in items:
                results.append(run_keyframe(kf, base, key, cwd, retries=args.retries, dry_run=args.dry_run))
        if not args.dry_run:
            manifest = os.path.join(cwd, "assets", "keyframes", "manifest.json")
            os.makedirs(os.path.dirname(manifest), exist_ok=True)
            json.dump({"results": results}, open(manifest, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            print(f"manifest -> {manifest}")
        ok_states = {"done", "dry_run_ok"}
        sys.exit(0 if all(r["status"] in ok_states for r in results) else 1)

    shots = [s for s in doc["shots"] if want is None or s["id"] in want]
    if args.lip_sync_only:
        shots = [s for s in shots if s.get("lip_sync")]
        if not shots:
            print("No shots marked `lip_sync: true` found.")
            sys.exit(0)

    outdir = os.path.join(cwd, "renders", args.tag)
    if not args.dry_run:
        os.makedirs(outdir, exist_ok=True)
    results = []
    if args.dry_run or args.workers <= 1 or len(shots) <= 1:
        for s in shots:
            results.append(run_video_shot(s, base, key, cwd, outdir, args.retries, dry_run=args.dry_run))
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            futs = [pool.submit(run_video_shot, s, base, key, cwd, outdir, args.retries, False) for s in shots]
            for f in concurrent.futures.as_completed(futs):
                results.append(f.result())
    if not args.dry_run:
        manifest = os.path.join(outdir, "manifest.json")
        json.dump({"tag": args.tag, "results": results}, open(manifest, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"manifest -> {manifest}")
    ok_states = {"done", "dry_run_ok"}
    sys.exit(0 if all(r["status"] in ok_states for r in results) else 1)


if __name__ == "__main__":
    main()
