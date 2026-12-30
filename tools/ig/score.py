"""Scoring and verdict helpers shared by CLI commands."""

from __future__ import annotations

from . import models


def summarize(findings) -> dict:
    """Return the deterministic score block used by reports and JSON output."""
    items = list(findings)
    return {
        "verdict": models.verdict_for(items),
        "score": models.score_for(items),
        "verdict_reason": models.verdict_reason(items),
        "counts": models.count_by_severity(items),
        "finding_count": len(items),
    }


def fail_on_ok(fail_on: str) -> bool:
    return fail_on in ("never", "critical", "high", "medium", "low", "info")
