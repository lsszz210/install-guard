"""Command line interface for Install Guard."""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__, diff as diff_mod, models, pkgcheck, report
from .scan import scan_dir
from .score import fail_on_ok

FAIL_ON_CHOICES = ("critical", "high", "medium", "low", "never")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="install-guard",
        description="Offline pre-install supply-chain audit for npm and Python projects (static, no network).",
    )
    parser.add_argument("--version", action="version", version=f"install-guard {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="scan a project's dependency install surface")
    p_scan.add_argument("--path", default=".", help="project directory to scan (default: .)")
    p_scan.add_argument("--format", choices=["text", "md", "json"], default="text")
    p_scan.add_argument("--out", default=None, help="report file path (default for md: 'Install Safety Report.md')")
    p_scan.add_argument("--fail-on", choices=FAIL_ON_CHOICES, default="high", help="exit 1 at or above this severity")

    p_name = sub.add_parser("namecheck", help="name-level typosquat check for one package")
    p_name.add_argument("--name", required=True, help="package name (e.g. lodash, requests)")
    p_name.add_argument("--ecosystem", choices=["npm", "pypi"], default="npm")
    p_name.add_argument("--format", choices=["text", "json"], default="text")

    p_diff = sub.add_parser("diff", help="diff two npm lockfiles (before/after an install)")
    p_diff.add_argument("--before", required=True, help="lockfile before the install")
    p_diff.add_argument("--after", required=True, help="lockfile after the install")
    p_diff.add_argument("--format", choices=["text", "md", "json"], default="text")
    p_diff.add_argument("--out", default=None, help="report file path (default for md: 'Install Safety Diff Report.md')")
    p_diff.add_argument("--fail-on", choices=FAIL_ON_CHOICES, default="high")

    p_rules = sub.add_parser("rules", help="list the 48 rules")
    p_rules.add_argument("--format", choices=["text", "json"], default="text")
    return parser


def _write(path: str, text: str) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def _fail_from_dicts(findings: list, fail_on: str) -> bool:
    if fail_on == "never":
        return False
    threshold = models.SEVERITY_ORDER[fail_on]
    for f in findings:
        sev = f.get("severity", "info")
        if sev != "info" and models.SEVERITY_ORDER.get(sev, 0) >= threshold:
            return True
    return False


def _cmd_scan(args) -> int:
    if not os.path.isdir(args.path):
        print(f"install-guard: not a directory: {args.path}", file=sys.stderr)
        return 2
    result = scan_dir(args.path)
    scanned_rel = args.path
    if args.format == "json":
        payload = report.scan_json(result, scanned_rel)
        text = json.dumps(payload, ensure_ascii=False, indent=2)
        print(text)
        if args.out:
            _write(args.out, text + "\n")
    elif args.format == "md":
        md = report.render_markdown(result, scanned_rel)
        out = args.out or "Install Safety Report.md"
        _write(out, md)
        print(report.render_text(result, scanned_rel))
        print(f"\nReport written: {out}")
    else:
        text = report.render_text(result, scanned_rel)
        print(text)
        if args.out:
            _write(args.out, text + "\n")
    return 1 if models.should_fail(result.findings, args.fail_on) else 0


def _cmd_namecheck(args) -> int:
    result = pkgcheck.check_name(args.name, args.ecosystem)
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(pkgcheck.render_text(result))
    return 1 if result["flags"] else 0


def _cmd_diff(args) -> int:
    try:
        payload = diff_mod.diff_lockfiles(args.before, args.after)
    except (ValueError, OSError) as exc:
        print(f"install-guard diff: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        text = json.dumps(payload, ensure_ascii=False, indent=2)
        print(text)
        if args.out:
            _write(args.out, text + "\n")
    elif args.format == "md":
        md = diff_mod.render_markdown(payload)
        out = args.out or "Install Safety Diff Report.md"
        _write(out, md)
        print(diff_mod.render_text(payload))
        print(f"\nReport written: {out}")
    else:
        print(diff_mod.render_text(payload))
    return 1 if _fail_from_dicts(payload["findings"], args.fail_on) else 0


def _cmd_rules(args) -> int:
    if args.format == "json":
        print(json.dumps(report.rules_json(), ensure_ascii=False, indent=2))
    else:
        print(report.rules_text(), end="")
    return 0


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not fail_on_ok(getattr(args, "fail_on", "high")):
        parser.error("invalid --fail-on")
    if args.command == "scan":
        return _cmd_scan(args)
    if args.command == "namecheck":
        return _cmd_namecheck(args)
    if args.command == "diff":
        return _cmd_diff(args)
    if args.command == "rules":
        return _cmd_rules(args)
    return 2
