"""Reel Viral Auditor — Empirical pre-publish short-form video diagnostic tool measuring hook onset delay, cut cadence, dead air, static shots, and EBU R128 loudness with mobile PNG scorecard generation."""

__version__ = "0.2.0"
from . import v2_extensions
__all__ = ['telemetry', 'scorecard', 'v2_extensions', '__version__']
