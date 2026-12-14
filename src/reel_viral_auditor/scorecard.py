#!/usr/bin/env python3
"""Render the dark mobile-style Viral Check Scorecard PNG from evaluation.json."""

import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def _font(px: int, bold: bool = False):
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, px)
    return ImageFont.load_default()


def render_card(data: dict, out_path: Path):
    W, H = 1080, 1540
    im = Image.new("RGB", (W, H), (11, 12, 18))
    d = ImageDraw.Draw(im)

    readiness = int(data.get("viralReadiness", 82))
    hook_score = int(data.get("hookScore", 79))
    verdict = data.get("verdict", "POST AFTER QUICK FIXES").upper()
    accent = (34, 197, 94) if readiness >= 85 else ((234, 179, 8) if readiness >= 70 else (239, 68, 68))

    # Outer phone card shell
    d.rounded_rectangle([44, 44, W - 44, H - 44], radius=48, fill=(18, 20, 30), outline=(48, 52, 74), width=2)
    d.text((96, 94), "VIRAL CHECK  •  DUAL-JUDGE DIAGNOSTIC", fill=(167, 139, 250), font=_font(24, True))

    # Score blocks
    d.rounded_rectangle([88, 156, 520, 390], radius=32, fill=(25, 28, 42), outline=accent, width=3)
    d.text((122, 184), "VIRAL READINESS", fill=(148, 163, 184), font=_font(22, True))
    d.text((122, 224), f"{readiness}/100", fill=(248, 250, 252), font=_font(86, True))

    d.rounded_rectangle([560, 156, 992, 390], radius=32, fill=(25, 28, 42), outline=(99, 102, 241), width=2)
    d.text((594, 184), "HOOK SCORE (0-3S)", fill=(148, 163, 184), font=_font(22, True))
    d.text((594, 224), f"{hook_score}/100", fill=(248, 250, 252), font=_font(86, True))

    # Verdict pill
    d.rounded_rectangle([88, 418, 992, 494], radius=22, fill=accent)
    d.text((120, 438), f"VERDICT:  {verdict}", fill=(10, 12, 16), font=_font(28, True))

    # Checklist pills
    d.text((92, 530), "FIRST-3S CHECKLIST", fill=(203, 213, 225), font=_font(24, True))
    checks = data.get("checklist", [
        {"label": "First Frame", "pass": True},
        {"label": "Sound-Off Text", "pass": True},
        {"label": "Speech <400ms", "pass": False},
        {"label": "Clear Payoff", "pass": True},
    ])
    cx = 88
    for item in checks[:4]:
        ok = bool(item.get("pass", True))
        bg = (22, 58, 38) if ok else (68, 26, 30)
        fg = (134, 239, 172) if ok else (252, 165, 165)
        txt = f"{'PASS' if ok else 'FIX '} • {item['label']}"
        d.rounded_rectangle([cx, 574, cx + 216, 636], radius=16, fill=bg)
        d.text((cx + 16, 591), txt[:18], fill=fg, font=_font(20, True))
        cx += 228

    # 6-Viewer Panel
    d.text((92, 676), "6-VIEWER SIMULATED PANEL (FIRST 3 SECONDS)", fill=(203, 213, 225), font=_font(24, True))
    panel = data.get("panel", [
        {"persona": "Scroller",   "vote": "STAY",  "reason": "Immediate motion & clear headline"},
        {"persona": "Sceptic",    "vote": "SWIPE", "reason": "Claim needs concrete number earlier"},
        {"persona": "Beginner",   "vote": "STAY",  "reason": "Simple promise without jargon"},
        {"persona": "Expert",     "vote": "STAY",  "reason": "Specific mechanism teased"},
        {"persona": "Buyer",      "vote": "STAY",  "reason": "Outcome matches pain point"},
        {"persona": "Competitor", "vote": "STAY",  "reason": "Tighter pacing than average reel"},
    ])
    py = 722
    for p_item in panel[:6]:
        stay = str(p_item.get("vote", "STAY")).upper() == "STAY"
        d.rounded_rectangle([88, py, 992, py + 66], radius=16, fill=(24, 27, 40))
        badge_col = (34, 197, 94) if stay else (239, 68, 68)
        d.rounded_rectangle([104, py + 14, 208, py + 52], radius=10, fill=badge_col)
        d.text((126, py + 20), "STAY" if stay else "SWIPE", fill=(10, 12, 16), font=_font(20, True))
        d.text((228, py + 19), f"{p_item['persona']}:", fill=(248, 250, 252), font=_font(22, True))
        d.text((385, py + 20), str(p_item.get("reason", ""))[:48], fill=(148, 163, 184), font=_font(21, False))
        py += 76

    # Top 3 Timestamped Fixes
    d.text((92, 1204), "TOP 3 TIMESTAMPED FIXES", fill=(203, 213, 225), font=_font(24, True))
    fixes = data.get("topFixes", [
        "0:00 — Trim 0.45s pre-speech breath so first word hits Frame 1.",
        "0:01 — Add 5-word sound-off hook headline above eye line.",
        "0:06 — Break static shot with 1.10x punch-in or B-roll card."
    ])
    fy = 1250
    for idx, fx in enumerate(fixes[:3], 1):
        d.rounded_rectangle([88, fy, 992, fy + 64], radius=16, fill=(28, 25, 46))
        d.text((112, fy + 18), f"#{idx}  {fx[:66]}", fill=(237, 233, 254), font=_font(22, False))
        fy += 74

    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path)
    print(f"Wrote Viral Check Scorecard -> {out_path}")


def main():
    p = argparse.ArgumentParser(description="Render Viral Check Scorecard PNG.")
    p.add_argument("evaluation_json", nargs="?", default=None, help="Path to evaluation.json (optional; renders sample if omitted)")
    p.add_argument("--out", default="./viral_scorecard.png")
    args = p.parse_args()
    data = json.loads(Path(args.evaluation_json).read_text(encoding="utf-8")) if args.evaluation_json else {}
    render_card(data, Path(args.out).resolve())


if __name__ == "__main__":
    main()
