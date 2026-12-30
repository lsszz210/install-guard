"""Text / Markdown / JSON renderers for Install Guard."""

from __future__ import annotations

from datetime import datetime, timezone, timedelta

from . import __version__, catalog, models
from .score import summarize

KST = timezone(timedelta(hours=9))
TOOL = "install-guard"

LIMITS = (
    "Static, offline review only: nothing was downloaded, installed or executed, and no "
    "registry, advisory feed or online malware database was queried.",
    "Name checks compare against a bundled list of popular packages (2026-12) — a CLEAR "
    "result is not a proof of safety.",
    "Lockfile entries are checked as written; a stale lockfile can hide the version an "
    "install would actually resolve.",
    "Files over 256 KiB, symlinks, binary files, node_modules and virtualenvs are skipped.",
)


def now_kst() -> str:
    return datetime.now(KST).strftime("%Y-%m-%d %H:%M (KST, +0900)")


def _rule_table(findings: list) -> str:
    """Markdown table of findings."""
    rows = [
        "| # | Rule | Severity | File | Finding |",
        "| --- | --- | --- | --- | --- |",
    ]
    for i, f in enumerate(findings, 1):
        msg = f.message.replace("|", "/")
        rows.append(f"| {i} | {f.rule_id} | {f.severity} | `{f.file}` | {msg} |")
    return "\n".join(rows)


def _finding_sections(findings: list) -> str:
    blocks = []
    for i, f in enumerate(findings, 1):
        lines = [
            f"### {i}. {f.rule_id} — {f.title}",
            f"- **Severity:** {f.severity}",
            f"- **File:** `{f.file}`",
            f"- **Finding:** {f.message}",
        ]
        if f.evidence:
            lines.append("- **Evidence:**")
            for ev in f.evidence:
                safe = str(ev).replace("`", "'")
                lines.append(f"  - `{safe}`")
        if f.fix:
            lines.append(f"- **Fix:** {f.fix}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def _next_steps(findings: list) -> str:
    lines = []
    seen = set()
    for f in findings:
        if f.severity == "info" or f.rule_id in seen:
            continue
        seen.add(f.rule_id)
        lines.append(f"{len(lines) + 1}. **[{f.severity}] {f.rule_id}** — {f.fix}")
        if len(lines) >= 8:
            break
    if not lines:
        lines.append("1. No static red flags to fix. Still install with lifecycle scripts disabled (`npm ci --ignore-scripts`, `pip install --require-hashes`) and review any new lockfile entry.")
    else:
        lines.append(f"{len(lines) + 1}. After changes, re-run the scan and confirm the score/verdict.")
    return "\n".join(lines)


def render_markdown(result, scanned_rel: str = ".") -> str:
    findings = list(result.findings)
    s = summarize(findings)
    counts = s["counts"]
    head = [
        "# Install Safety Report",
        "",
        f"- **Verdict:** {s['verdict']} — {models.VERDICT_TEXT[s['verdict']].split(' — ', 1)[1]}",
        f"- **Install Safety Score:** {s['score']}/100",
        f"- **Scanned at:** {now_kst()}",
        f"- **Path:** `{scanned_rel}`",
        "- **Method:** static offline review of dependency files (no network, no code executed)",
        "",
        "## Summary",
        "",
        "| Severity | Count |",
        "| --- | --- |",
        f"| Critical | {counts['critical']} |",
        f"| High | {counts['high']} |",
        f"| Medium | {counts['medium']} |",
        f"| Low | {counts['low']} |",
        f"| Info | {counts['info']} |",
        f"| Findings total | {s['finding_count']} |",
        f"| Files read | {len(result.files_read)} |",
        "",
        f"**Verdict reason:** {s['verdict_reason']}",
        "",
        "## Findings",
        "",
    ]
    if findings:
        body = _rule_table(findings) + "\n\n" + _finding_sections(findings)
    else:
        body = "No findings."
    files_lines = ", ".join(f"`{p}`" for p in result.files_read) if result.files_read else "(none)"
    parts = [
        "\n".join(head),
        body,
        "",
        "## Files read",
        "",
        files_lines,
        "",
        "## Next steps",
        "",
        _next_steps(findings),
        "",
    ]
    if result.notes:
        parts.extend(["## Notes", ""] + [f"- {n}" for n in result.notes] + [""])
    parts.extend(["## Limits", ""] + [f"- {t}" for t in LIMITS] + [""])
    return "\n".join(parts)


def render_text(result, scanned_rel: str = ".") -> str:
    """Short console preview (the full report goes to --out / JSON)."""
    findings = list(result.findings)
    s = summarize(findings)
    counts = s["counts"]
    lines = [
        f"Install Guard — {scanned_rel}",
        f"Verdict: {s['verdict']}   Score: {s['score']}/100   "
        f"(critical {counts['critical']} · high {counts['high']} · medium {counts['medium']} · "
        f"low {counts['low']} · info {counts['info']})",
    ]
    if findings:
        lines.append("")
        for f in findings:
            lines.append(f"[{f.severity.upper():8}] {f.rule_id}  {f.file}  — {f.message}")
    else:
        lines.append("No findings.")
    lines.append("")
    lines.append(s["verdict_reason"])
    lines.append("Static offline scan — CLEAR is not a proof of safety.")
    return "\n".join(lines)


def scan_json(result, scanned_rel: str = ".") -> dict:
    findings = list(result.findings)
    s = summarize(findings)
    out = {
        "tool": TOOL,
        "version": __version__,
        "generated_at": now_kst(),
        "path": scanned_rel,
        "verdict": s["verdict"],
        "score": s["score"],
        "verdict_reason": s["verdict_reason"],
        "counts": s["counts"],
        "findings": [f.to_dict() for f in models.sort_findings(findings)],
        "files_read": list(result.files_read),
        "notes": list(result.notes),
        "stats": dict(result.stats),
    }
    return out


def rules_text() -> str:
    lines = []
    for fam, label in catalog.FAMILIES:
        lines.append(f"\n## {fam} — {label}")
        for r in catalog.RULES:
            if r["family"] == fam:
                lines.append(f"{r['id']}  [{r['severity']}]  {r['title']}")
    return "\n".join(lines).strip() + "\n"


def rules_json() -> dict:
    return {"tool": TOOL, "version": __version__, "rule_count": len(catalog.RULES), "rules": [dict(r) for r in catalog.RULES]}
