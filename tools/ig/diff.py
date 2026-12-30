"""`diff` — compare two npm lockfiles (before/after an install)."""

from __future__ import annotations

import os

from . import __version__, files, lockfile_rules, models
from .models import sort_findings
from .report import LIMITS, now_kst
from .score import summarize


def load_lock_entries(path: str):
    """Return (entries, error). Only package-lock.json / npm-shrinkwrap.json JSON locks."""
    data_json, err = files.load_json(path)
    if err or not isinstance(data_json, dict):
        return None, err or "not a JSON object"
    if "packages" not in data_json and "dependencies" not in data_json:
        return None, "not an npm lockfile (no packages/dependencies)"
    return lockfile_rules.parse_npm_lock(data_json), None


def _index(entries: list) -> dict:
    idx = {}
    for e in entries:
        if e.get("link"):
            continue
        idx[(e["name"], e.get("version", ""))] = e
    return idx


def diff_lockfiles(before_path: str, after_path: str) -> dict:
    """Diff two npm lockfiles and flag risky new entries."""
    b_entries, b_err = load_lock_entries(before_path)
    if b_err:
        raise ValueError(f"before lockfile: {b_err}")
    a_entries, a_err = load_lock_entries(after_path)
    if a_err:
        raise ValueError(f"after lockfile: {a_err}")
    b_idx = _index(b_entries)
    a_idx = _index(a_entries)

    added = [a_idx[k] for k in sorted(a_idx) if k not in b_idx]
    removed = [b_idx[k] for k in sorted(b_idx) if k not in a_idx]
    b_names, a_names = {}, {}
    for name, ver in b_idx:
        b_names.setdefault(name, []).append(ver)
    for name, ver in a_idx:
        a_names.setdefault(name, []).append(ver)
    changed = []
    for name in sorted(set(b_names) & set(a_names)):
        if sorted(b_names[name]) != sorted(a_names[name]):
            changed.append({"name": name, "before": sorted(b_names[name]), "after": sorted(a_names[name])})

    after_rel = os.path.basename(after_path)
    findings = lockfile_rules.check_entries(after_rel, added)
    findings = sort_findings(findings)
    s = summarize(findings)

    added_rows = [
        {
            "name": e["name"],
            "version": e.get("version", ""),
            "resolved": e.get("resolved", ""),
            "integrity": e.get("integrity", ""),
            "has_install_script": bool(e.get("has_install_script")),
        }
        for e in added
    ]
    removed_rows = [{"name": e["name"], "version": e.get("version", "")} for e in removed]
    return {
        "tool": "install-guard",
        "version": __version__,
        "generated_at": now_kst(),
        "before": before_path,
        "after": after_path,
        "verdict": s["verdict"],
        "score": s["score"],
        "verdict_reason": s["verdict_reason"],
        "counts": s["counts"],
        "added": added_rows,
        "removed": removed_rows,
        "changed": changed,
        "added_count": len(added_rows),
        "removed_count": len(removed_rows),
        "changed_count": len(changed),
        "findings": [f.to_dict() for f in findings],
        "install_script_added": [e["name"] for e in added if e.get("has_install_script")],
    }


def render_text(d: dict) -> str:
    lines = [
        f"Install Guard diff — {d['before']} → {d['after']}",
        f"Added {d['added_count']} · Removed {d['removed_count']} · Changed {d['changed_count']}",
        f"Verdict: {d['verdict']}   Score: {d['score']}/100",
    ]
    if d["added"]:
        lines.append("")
        lines.append("New packages:")
        for e in d["added"][:40]:
            flag = "  [has install script]" if e["has_install_script"] else ""
            ver = f"@{e['version']}" if e["version"] else ""
            lines.append(f"  + {e['name']}{ver}{flag}")
        if len(d["added"]) > 40:
            lines.append(f"  … and {len(d['added']) - 40} more")
    if d["changed"]:
        lines.append("")
        lines.append("Changed versions:")
        for c in d["changed"]:
            lines.append(f"  ~ {c['name']}: {', '.join(c['before']) or '-'} → {', '.join(c['after']) or '-'}")
    if d["findings"]:
        lines.append("")
        for f in d["findings"]:
            lines.append(f"[{f['severity'].upper():8}] {f['rule_id']}  — {f['message']}")
    lines.append("")
    lines.append(d["verdict_reason"])
    return "\n".join(lines)


def render_markdown(d: dict) -> str:
    lines = [
        "# Install Safety Diff Report",
        "",
        f"- **Verdict:** {d['verdict']} — {models.VERDICT_TEXT[d['verdict']].split(' — ', 1)[1]}",
        f"- **Install Safety Score:** {d['score']}/100",
        f"- **Generated at:** {d['generated_at']}",
        f"- **Before:** `{d['before']}`",
        f"- **After:** `{d['after']}`",
        "",
        "## Summary",
        "",
        f"- New packages: {d['added_count']}",
        f"- Removed packages: {d['removed_count']}",
        f"- Changed versions: {d['changed_count']}",
        f"- New packages with install scripts: {len(d['install_script_added'])}",
        "",
        f"**Verdict reason:** {d['verdict_reason']}",
        "",
        "## New packages",
        "",
    ]
    if d["added"]:
        lines += ["| Package | Version | Install script | Resolved host |", "| --- | --- | --- | --- |"]
        for e in d["added"]:
            host = e["resolved"].split("/")[2] if "://" in e["resolved"] else ""
            lines.append(
                f"| {e['name']} | {e['version'] or '-'} | {'yes' if e['has_install_script'] else 'no'} | {host or '-'} |"
            )
    else:
        lines.append("No new packages.")
    lines.append("")
    if d["changed"]:
        lines += ["## Changed versions", ""]
        for c in d["changed"]:
            lines.append(f"- {c['name']}: {', '.join(c['before']) or '-'} → {', '.join(c['after']) or '-'}")
        lines.append("")
    lines += ["## Findings", ""]
    if d["findings"]:
        lines += ["| # | Rule | Severity | What |", "| --- | --- | --- | --- |"]
        for i, f in enumerate(d["findings"], 1):
            lines.append(f"| {i} | {f['rule_id']} | {f['severity']} | {f['message'].replace('|', '/')} |")
        lines.append("")
        for i, f in enumerate(d["findings"], 1):
            lines.append(f"### {i}. {f['rule_id']} — {f['title']}")
            lines.append(f"- **Severity:** {f['severity']}")
            if f["evidence"]:
                lines.append("- **Evidence:**")
                for ev in f["evidence"]:
                    lines.append(f"  - `{str(ev).replace('`', chr(39))}`")
            lines.append(f"- **Fix:** {f['fix']}")
            lines.append("")
    else:
        lines += ["No findings on the new packages.", ""]
    lines += ["## Limits", ""] + [f"- {t}" for t in LIMITS] + [""]
    return "\n".join(lines)
