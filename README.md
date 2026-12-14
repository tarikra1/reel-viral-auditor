# Reel Viral Auditor (`reel-viral-auditor`)

[![CI](https://github.com/tarikra1/reel-viral-auditor/actions/workflows/ci.yml/badge.svg)](https://github.com/tarikra1/reel-viral-auditor/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/tarikra1/reel-viral-auditor?include_prereleases)](https://github.com/tarikra1/reel-viral-auditor/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](pyproject.toml)

> Empirical pre-publish short-form video diagnostic tool measuring hook onset delay, cut cadence, dead air, static shots, and EBU R128 loudness with mobile PNG scorecard generation.

---

## Why `reel-viral-auditor` Exists

Creators and editing pipelines often guess why a short-form video underperformed when objective technical defects—a 650ms pre-speech breath on frame 1, dead-air pauses exceeding 0.35s, 6-second static locked shots, or `-22 LUFS` quiet audio—caused early viewer swipe-away. `reel-viral-auditor` measures empirical audio-visual retention telemetry with FFmpeg + OpenCV, computes deterministic Hook & Readiness scores, prescribes timestamped fixes, and renders a dark-mode diagnostic Scorecard PNG.

---

## Architecture

```mermaid
flowchart LR
    A["9:16 Reel / Short / TikTok MP4"] --> B["Audio Audit: Speech Onset ms + Dead-Air Gaps + LUFS"]
    A --> C["Visual Audit: 0-3s Hook Strip + HSV Cut Cadence + Static Holds"]
    B & C --> D["Deterministic Retention Rubric Scorer (0-100)"]
    D --> E["Timestamped Fix Prescriptions + Mobile Scorecard PNG"]
```

---

## Installation

```bash
# Core lightweight CLI & library
pip install git+https://github.com/tarikra1/reel-viral-auditor.git

# Local editable development setup with test suite
git clone https://github.com/tarikra1/reel-viral-auditor.git
cd reel-viral-auditor
pip install -e ".[dev]"
```

Optional runtime extras (when applicable):

```bash
pip install "reel-viral-auditor[cv]"
```

---

## Quick Start

### Command-Line Interface (`reel-audit`)

```bash
# Inspect version and structured package diagnostics
reel-audit --version
reel-audit --info-json

# Measure empirical audio/visual retention telemetry from an MP4 reel
reel-audit analyze ./final_reel.mp4 --out-dir ./audit_out

# Score telemetry against platform retention thresholds and render Scorecard PNG
reel-audit scorecard ./audit_out/telemetry.json --out ./audit_out/scorecard.png
```

### Python API

```python
import reel_viral_auditor

print(reel_viral_auditor.__version__)
```

---

## Maintainer Workflow & OpenAI Codex Automation

This repository includes an explicit [`AGENTS.md`](AGENTS.md) operational contract designed for **OpenAI Codex** and automated maintainer workflows:

- **Automated Pull Request Verification:** Multi-version Python matrix (`3.10`, `3.11`, `3.12`) executes `pytest` on every push and pull request via [`.github/workflows/ci.yml`](.github/workflows/ci.yml).
- **Zero-Touch Tag & Release Publishing:** Merging a version bump into `main` triggers [`.github/workflows/release.yml`](.github/workflows/release.yml) to verify tests, create an annotated Git tag, and publish official GitHub Release notes.
- **Triage & Security Guardrails:** Contributors and Codex agents follow strict zero-PII, cross-platform path portability, and deterministic unit-test coverage rules documented in [`AGENTS.md`](AGENTS.md) and [`CONTRIBUTING.md`](CONTRIBUTING.md).

---

## Running Tests

```bash
pytest
```

## License

Released under the [MIT License](LICENSE). Maintained by [@tarikra1](https://github.com/tarikra1).
