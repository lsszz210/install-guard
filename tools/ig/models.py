"""Data models, severity weights, scoring and verdict rules for Install Guard."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Optional

# Severity order (higher is worse) and point weights.
SEVERITY_ORDER = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}
SEVERITY_WEIGHTS = {"critical": 30, "high": 15, "medium": 7, "low": 2, "info": 0}
SEVERITIES = ("critical", "high", "medium", "low", "info")

# Verdicts.
CLEAR = "CLEAR"
REVIEW = "REVIEW"
BLOCK = "BLOCK"

VERDICT_TEXT = {
    BLOCK: "BLOCK — fix the critical/high findings before running an install",
    REVIEW: "REVIEW — review the findings before running an install",
    CLEAR: "CLEAR — no static red flags found (not a proof of safety)",
}


@dataclass
class Finding:
    """One rule hit. One finding per rule per file (matches are aggregated)."""

    rule_id: str
    severity: str
    file: str
    title: str
    message: str
    evidence: list = field(default_factory=list)  # list of strings (masked, clipped)
    fix: str = ""

    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "severity": self.severity,
            "file": self.file,
            "title": self.title,
            "message": self.message,
            "evidence": list(self.evidence),
            "fix": self.fix,
        }


@dataclass
class ScanResult:
    """Result of scanning one directory (or one lockfile diff)."""

    path: str
    findings: list = field(default_factory=list)
    files_read: list = field(default_factory=list)
    notes: list = field(default_factory=list)  # non-finding notes/warnings
    stats: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "path": self.path,
            "findings": [f.to_dict() for f in sort_findings(self.findings)],
            "files_read": list(self.files_read),
            "notes": list(self.notes),
            "stats": dict(self.stats),
        }


def sort_findings(findings: Iterable[Finding]) -> list:
    """Worst first, then by rule id, then by file (stable, deterministic)."""
    return sorted(
        findings,
        key=lambda f: (-SEVERITY_ORDER.get(f.severity, 0), f.rule_id, f.file, f.message),
    )


def count_by_severity(findings: Iterable[Finding]) -> dict:
    counts = {s: 0 for s in SEVERITIES}
    for f in findings:
        if f.severity in counts:
            counts[f.severity] += 1
    return counts


def score_for(findings: Iterable[Finding]) -> int:
    """100 minus weights; clamped at 0. info findings cost nothing."""
    total = 0
    for f in findings:
        total += SEVERITY_WEIGHTS.get(f.severity, 0)
    return max(0, 100 - total)


def verdict_for(findings: Iterable[Finding]) -> str:
    """BLOCK on any critical or score < 60; REVIEW on any high/medium or score < 90."""
    items = list(findings)
    score = score_for(items)
    counts = count_by_severity(items)
    if counts["critical"] > 0 or score < 60:
        return BLOCK
    if counts["high"] > 0 or counts["medium"] > 0 or score < 90:
        return REVIEW
    return CLEAR


def verdict_reason(findings: Iterable[Finding]) -> str:
    """One deterministic sentence explaining the verdict."""
    items = list(findings)
    counts = count_by_severity(items)
    score = score_for(items)
    verdict = verdict_for(items)
    parts = [f"{counts[s]} {s}" for s in ("critical", "high", "medium", "low") if counts[s]]
    tail = ", ".join(parts) if parts else "no findings above info"
    if verdict == BLOCK:
        if counts["critical"]:
            head = f"{counts['critical']} critical finding(s)"
        else:
            head = f"score {score} is below 60"
        return f"BLOCK: {head}; {tail}; score {score}/100."
    if verdict == REVIEW:
        return f"REVIEW: {tail}; score {score}/100."
    return f"CLEAR: only low/info findings; score {score}/100."


def should_fail(findings: Iterable[Finding], fail_on: str) -> bool:
    """Exit-code decision for --fail-on. `never` disables the gate."""
    if fail_on == "never":
        return False
    if fail_on not in SEVERITY_ORDER:
        raise ValueError(f"unknown fail-on level: {fail_on}")
    threshold = SEVERITY_ORDER[fail_on]
    for f in findings:
        if SEVERITY_ORDER.get(f.severity, 0) >= threshold and f.severity != "info":
            return True
    return False


def clip(text: str, limit: int = 96) -> str:
    """Collapse whitespace and clip an evidence excerpt."""
    s = " ".join(str(text).split())
    if len(s) <= limit:
        return s
    return s[: limit - 1] + "…"


def finding_from_catalog(catalog_entry: dict, file: str, message: str,
                         evidence: Optional[list] = None) -> Finding:
    """Build a Finding using the catalog's severity/title/fix (single source of truth)."""
    return Finding(
        rule_id=catalog_entry["id"],
        severity=catalog_entry["severity"],
        file=file,
        title=catalog_entry["title"],
        message=message,
        evidence=[clip(e) for e in (evidence or [])],
        fix=catalog_entry["fix"],
    )
