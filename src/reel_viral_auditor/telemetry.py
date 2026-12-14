#!/usr/bin/env python3
"""Extract empirical FFmpeg + OpenCV short-form retention telemetry from any Reel/TikTok/Short MP4."""

import argparse
import json
import re
import subprocess
from pathlib import Path
try:
    import cv2
except ImportError:
    cv2 = None
import numpy as np
from PIL import Image


def _probe_duration_and_size(video: Path) -> tuple[float, int, int, float]:
    cmd = [
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate:format=duration",
        "-of", "json", str(video)
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    info = json.loads(res.stdout)
    st = info["streams"][0]
    num, den = (st.get("r_frame_rate", "30/1").split("/") + ["1"])[:2]
    fps = float(num) / max(1.0, float(den))
    dur = float(info["format"].get("duration", 0.0))
    return dur, int(st["width"]), int(st["height"]), fps


def _analyze_audio(video: Path) -> dict:
    # Detect silences (>0.30s below -35dB) and speech start onset
    cmd = ["ffmpeg", "-i", str(video), "-af", "silencedetect=noise=-35dB:d=0.30,ebur128=peak=true", "-f", "null", "-"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    log = res.stderr

    starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", log)]
    gaps = []
    for s, e in zip(starts, ends):
        gaps.append({"start": round(s, 2), "end": round(e, 2), "dur": round(e - s, 2)})

    speech_start_ms = 0
    if gaps and gaps[0]["start"] <= 0.08:
        speech_start_ms = int(round(gaps[0]["end"] * 1000))

    lufs_matches = re.findall(r"I:\s*(-?[0-9.]+)\s*LUFS", log)
    lufs = float(lufs_matches[-1]) if lufs_matches else None
    dead_air_total = round(sum(g["dur"] for g in gaps if g["start"] > 0.1), 2)

    return {
        "speechStartMs": speech_start_ms,
        "deadAirSec": dead_air_total,
        "silenceGaps": gaps[:12],
        "integratedLufs": lufs,
    }


def _analyze_visuals(video: Path, out_dir: Path, dur: float, fps: float) -> dict:
    cap = cv2.VideoCapture(str(video))
    sample_times = [0.0, 0.75, 1.5, 2.25, min(max(0.1, dur - 0.05), 3.0)]
    strip_imgs = []
    for idx, ts in enumerate(sample_times):
        cap.set(cv2.CAP_PROP_POS_MSEC, ts * 1000.0)
        ok, bgr = cap.read()
        if ok:
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            im = Image.fromarray(rgb)
            if idx == 0:
                im.save(out_dir / "first_frame.png")
            strip_imgs.append(im)

    if strip_imgs:
        tw = 270
        th = int(tw * strip_imgs[0].height / max(1, strip_imgs[0].width))
        strip = Image.new("RGB", (tw * len(strip_imgs), th), (10, 10, 14))
        for i, im in enumerate(strip_imgs):
            strip.paste(im.resize((tw, th)), (i * tw, 0))
        strip.save(out_dir / "first_3s_strip.png")

    # Scan histogram deltas at ~10 fps to detect cuts & static holds
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    hop = max(1, int(round(fps / 10.0)))
    prev_hist = None
    prev_small = None
    cuts = []
    first3s_motion = []
    f_idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if f_idx % hop == 0:
            t = f_idx / fps
            small = cv2.resize(frame, (160, 284))
            hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
            hist = cv2.calcHist([hsv], [0, 1], None, [24, 24], [0, 180, 0, 256])
            cv2.normalize(hist, hist)
            if prev_hist is not None:
                diff = 1.0 - float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL))
                if diff > 0.32 and (not cuts or t - cuts[-1] >= 0.35):
                    cuts.append(round(t, 2))
            if prev_small is not None and t <= 3.0:
                first3s_motion.append(float(np.mean(np.abs(small.astype(np.float32) - prev_small.astype(np.float32)))))
            prev_hist = hist
            prev_small = small
        f_idx += 1
    cap.release()

    points = [0.0] + cuts + [round(dur, 2)]
    shot_lengths = [round(points[i + 1] - points[i], 2) for i in range(len(points) - 1)]
    longest_static = max(shot_lengths) if shot_lengths else round(dur, 2)
    avg_shot = round(sum(shot_lengths) / max(1, len(shot_lengths)), 2)

    return {
        "cutTimestamps": cuts,
        "cutCount": len(cuts),
        "cutsPer10s": round(len(cuts) / max(0.1, dur / 10.0), 2),
        "avgShotSec": avg_shot,
        "longestStaticShotSec": longest_static,
        "first3sMotionScore": round(float(np.mean(first3s_motion)), 2) if first3s_motion else 0.0,
    }


def _heuristic_pre_score(dur: float, audio: dict, vis: dict) -> dict:
    score = 84
    penalties = []
    if audio["speechStartMs"] > 500:
        score -= 12
        penalties.append(f"Delayed hook speech start ({audio['speechStartMs']}ms > 400ms target)")
    if audio["deadAirSec"] > 1.2:
        score -= 9
        penalties.append(f"Dead air totaling {audio['deadAirSec']}s")
    if vis["longestStaticShotSec"] > 4.0:
        score -= 10
        penalties.append(f"Static shot held for {vis['longestStaticShotSec']}s without visual change")
    if vis["first3sMotionScore"] < 3.5:
        score -= 8
        penalties.append("Low visual movement in the first 3.0 seconds")
    if audio["integratedLufs"] is not None and (audio["integratedLufs"] < -20 or audio["integratedLufs"] > -9):
        score -= 5
        penalties.append(f"Loudness ({audio['integratedLufs']} LUFS) off -14 LUFS social target")
    return {"telemetryBaselineScore": max(25, min(96, score)), "detectedIssues": penalties}


def main():
    p = argparse.ArgumentParser(description="Analyze a short-form video for Viral Check telemetry.")
    p.add_argument("video", help="Path to reel MP4/MOV")
    p.add_argument("--out", default="./viral-audit")
    args = p.parse_args()

    video = Path(args.video).resolve()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    dur, w, h, fps = _probe_duration_and_size(video)
    audio = _analyze_audio(video)
    vis = _analyze_visuals(video, out_dir, dur, fps)
    heur = _heuristic_pre_score(dur, audio, vis)

    report = {
        "video": str(video),
        "durationSec": round(dur, 2),
        "resolution": f"{w}x{h}",
        "fps": round(fps, 2),
        "audio": audio,
        "visual": vis,
        **heur,
        "artifacts": {
            "firstFrame": str(out_dir / "first_frame.png"),
            "first3sStrip": str(out_dir / "first_3s_strip.png"),
        }
    }
    out_json = out_dir / "telemetry.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
