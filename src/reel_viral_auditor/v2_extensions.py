"""v0.2.0 Extensions: Deterministic retention rubric scorer and CI `--fail-under` quality gate."""

from __future__ import annotations


def score_retention_telemetry(
    speech_start_ms: int,
    dead_air_sec: float,
    duration_sec: float,
    cut_count: int,
    integrated_lufs: float | None = -14.0,
) -> dict[str, object]:
    score = 100
    fixes: list[str] = []
    if speech_start_ms > 350:
        penalty = min(25, int((speech_start_ms - 350) / 40) + 6)
        score -= penalty
        fixes.append(f"0:00 — Trim {speech_start_ms}ms pre-speech onset delay below 250ms.")
    if dead_air_sec > 0.4:
        score -= min(25, int(dead_air_sec * 10))
        fixes.append(f"Timeline — Cut {dead_air_sec:.2f}s of dead-air pauses.")
    cadence = duration_sec / max(1, cut_count + 1)
    if cadence > 3.5:
        score -= 15
        fixes.append(f"Pacing — Average shot hold is {cadence:.1f}s; add B-roll or punch-zoom every 2.0-2.8s.")
    if integrated_lufs is not None and abs(integrated_lufs - (-14.0)) > 3.5:
        score -= 10
        fixes.append(f"Audio — Normalize loudness from {integrated_lufs:.1f} LUFS to -14.0 LUFS.")
    final_score = max(0, min(100, score))
    verdict = "READY TO POST" if final_score >= 85 else ("POST AFTER QUICK FIXES" if final_score >= 70 else "RE-EDIT HOOK & PACING")
    return {"viralReadiness": final_score, "verdict": verdict, "topFixes": fixes}
