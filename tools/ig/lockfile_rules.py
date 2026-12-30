"""LK rules — lockfile checks for package-lock.json / shrinkwrap / pnpm / yarn."""

from __future__ import annotations

import re

from . import catalog, data, files, typosquat
from .models import finding_from_catalog
from .npm_rules import host_of

_CAT = catalog.RULE_INDEX

_GIT_PREFIXES = ("git+", "git://", "ssh://", "github:", "gitlab:", "bitbucket:")


def parse_npm_lock(lock: dict) -> list:
    """Return package entries from a package-lock.json (v1, v2 or v3)."""
    entries = []
    packages = lock.get("packages")
    if isinstance(packages, dict) and packages:
        for key in sorted(packages):
            if key == "":
                continue
            e = packages[key]
            if not isinstance(e, dict):
                continue
            name = key.split("node_modules/")[-1]
            entries.append(
                {
                    "name": name,
                    "version": str(e.get("version", "")),
                    "resolved": str(e.get("resolved", "") or ""),
                    "integrity": str(e.get("integrity", "") or ""),
                    "has_install_script": bool(e.get("hasInstallScript")),
                    "link": bool(e.get("link")),
                }
            )
        return entries
    deps = lock.get("dependencies")
    if isinstance(deps, dict):
        entries.extend(_walk_v1(deps))
    return entries


def _walk_v1(deps: dict) -> list:
    out = []
    for name in sorted(deps):
        e = deps[name]
        if not isinstance(e, dict):
            continue
        out.append(
            {
                "name": name,
                "version": str(e.get("version", "")),
                "resolved": str(e.get("resolved", "") or ""),
                "integrity": str(e.get("integrity", "") or ""),
                "has_install_script": False,
                "link": False,
            }
        )
        sub = e.get("dependencies")
        if isinstance(sub, dict):
            out.extend(_walk_v1(sub))
    return out


def check_entries(rel: str, entries: list) -> list:
    """Apply LK-301..LK-309 (and LK-306/LK-308/LK-309) to parsed lockfile entries."""
    findings = []
    ev_301, ev_302, ev_303, ev_304, ev_305, ev_306, ev_308, ev_309 = ([] for _ in range(8))
    for e in sorted(entries, key=lambda x: (x["name"], x.get("version", ""))):
        name = e["name"]
        ver = e.get("version", "")
        resolved = e.get("resolved", "") or ""
        integrity = e.get("integrity", "") or ""
        label = f"{name}@{ver}" if ver else name
        if e.get("link"):
            continue
        low = resolved.lower()
        host = host_of(resolved) if resolved else ""
        if resolved:
            if low.startswith("http://"):
                ev_302.append(f"{label} — resolved: {resolved}")
            elif low.startswith(data.GIT_URL_SPEC_PREFIXES[:3]) or low.startswith(_GIT_PREFIXES[3:]):
                ev_306.append(f"{label} — resolved: {resolved}")
            elif low.startswith("file:") or resolved.startswith("/") or resolved.startswith("~"):
                if ".." in resolved or resolved.startswith("file:/") or resolved.startswith("/") or resolved.startswith("~"):
                    ev_305.append(f"{label} — resolved: {resolved}")
            elif host and host not in data.NPM_OFFICIAL_HOSTS:
                ev_301.append(f"{label} — resolved: {resolved}")
            elif host in data.NPM_OFFICIAL_HOSTS and not integrity:
                ev_303.append(f"{label} — no integrity")
        if e.get("has_install_script"):
            ev_304.append(label)
        if integrity.startswith("sha1-"):
            ev_309.append(f"{label} — integrity: {integrity[:24]}…")
        hits = typosquat.classify(name, "npm")
        for h in hits:
            if h["kind"] in ("typo1", "sep_variant"):
                ev_308.append(f"{label} — {typosquat.describe(h)}")
                break

    if ev_301:
        findings.append(finding_from_catalog(_CAT["LK-301"], rel, f"{len(ev_301)} locked package(s) resolve from a non-npmjs host", ev_301[:12]))
    if ev_302:
        findings.append(finding_from_catalog(_CAT["LK-302"], rel, f"{len(ev_302)} locked package(s) resolve over http://", ev_302[:12]))
    if ev_303:
        findings.append(finding_from_catalog(_CAT["LK-303"], rel, f"{len(ev_303)} registry package(s) missing an integrity hash", ev_303[:12]))
    if ev_304:
        findings.append(finding_from_catalog(_CAT["LK-304"], rel, f"{len(ev_304)} locked package(s) declare install scripts", ev_304[:15]))
    if ev_305:
        findings.append(finding_from_catalog(_CAT["LK-305"], rel, f"{len(ev_305)} local-path entry(ies) point outside the project", ev_305[:12]))
    if ev_306:
        findings.append(finding_from_catalog(_CAT["LK-306"], rel, f"{len(ev_306)} locked package(s) resolve from git or ssh", ev_306[:12]))
    if ev_308:
        findings.append(finding_from_catalog(_CAT["LK-308"], rel, f"{len(ev_308)} locked package name(s) are typosquats", ev_308[:12]))
    if ev_309:
        findings.append(finding_from_catalog(_CAT["LK-309"], rel, f"{len(ev_309)} lockfile entr(ies) use a legacy sha1 integrity hash", ev_309[:12]))
    return findings


def scan_pnpm_lock(rel: str, text: str) -> list:
    """Lightweight pnpm-lock.yaml scan: tarball URLs, integrity, package names."""
    entries = []
    current = None
    name_re = re.compile(r"^\s{2,4}['\"]?(@?[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)?)@[^'\":\s]+['\"]?:\s*$")
    tarball_re = re.compile(r"tarball:\s*['\"]?(https?://[^\s'\"]+|git\+[^\s'\"]+|ssh://[^\s'\"]+)")
    integrity_re = re.compile(r"integrity:\s*['\"]?([A-Za-z0-9+/=_-]+)")
    for line in text.splitlines():
        m = name_re.match(line)
        if m:
            current = {
                "name": m.group(1),
                "version": "",
                "resolved": "",
                "integrity": "",
                "has_install_script": False,
                "link": False,
            }
            entries.append(current)
            continue
        m = tarball_re.search(line)
        if m:
            target = current if current is not None else {"name": "(tarball)", "version": "", "resolved": "", "integrity": "", "has_install_script": False, "link": False}
            target["resolved"] = m.group(1)
            if target is not current:
                entries.append(target)
            continue
        m = integrity_re.search(line)
        if m:
            target = current if current is not None else {"name": "(integrity)", "version": "", "resolved": "", "integrity": "", "has_install_script": False, "link": False}
            target["integrity"] = m.group(1)
            if target is not current:
                entries.append(target)
    return check_entries(rel, entries)


def scan_yarn_lock(rel: str, text: str) -> list:
    """Lightweight yarn.lock (v1) scan: resolved URLs, integrity, entry names."""
    entries = []
    current = None
    name_re = re.compile(r"^\"?(@?[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)?)@[^\n:]+:\s*$")
    resolved_re = re.compile(r"^\s+resolved\s+\"?(https?://[^\s\"]+|git\+[^\s\"]+|ssh://[^\s\"]+)\"?")
    integrity_re = re.compile(r"^\s+integrity\s+\"?([A-Za-z0-9+/=_-]+)\"?")
    for line in text.splitlines():
        m = name_re.match(line)
        if m:
            current = {
                "name": m.group(1),
                "version": "",
                "resolved": "",
                "integrity": "",
                "has_install_script": False,
                "link": False,
            }
            entries.append(current)
            continue
        m = resolved_re.match(line)
        if m and current is not None:
            current["resolved"] = m.group(1)
            continue
        m = integrity_re.match(line)
        if m and current is not None:
            current["integrity"] = m.group(1)
    return check_entries(rel, entries)


def missing_manifest_deps(manifest_names: list, entries: list) -> list:
    """Names declared in package.json that do not appear in the lockfile."""
    present = set()
    for e in entries:
        n = e["name"]
        if n and not n.startswith("("):
            present.add(n.lower())
    return [n for n in sorted(set(manifest_names)) if n.lower() not in present]
