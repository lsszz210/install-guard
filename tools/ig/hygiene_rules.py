"""HY rules — install hygiene and CI workflow checks."""

from __future__ import annotations

import re

from . import catalog
from .models import finding_from_catalog

_CAT = catalog.RULE_INDEX

_USES_RE = re.compile(r"^\s*(?:-\s*)?uses\s*:\s*['\"]?([^'\"\s#]+)['\"]?")
_MUTABLE_REFS = {"main", "master", "head", "latest", "develop", "dev", "canary"}
_SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")
_WRITE_ALL_RE = re.compile(r"permissions\s*:\s*write-all\b")
_PIPE_SHELL_RE = re.compile(r"(?:curl|wget)[^\n]*\|\s*(?:sudo\s+)?(?:bash|sh|zsh)\b", re.IGNORECASE)
_PIPE_IEX_RE = re.compile(r"(?:iwr|Invoke-WebRequest|irm|Invoke-RestMethod)[^\n]*\|\s*iex\b", re.IGNORECASE)
_NPM_INSTALL_RE = re.compile(r"\bnpm\s+(?:install|i)\b")
_PRIVILEGED_TRIGGERS = ("pull_request_target", "workflow_run")


def check_workflow(rel: str, text: str) -> list:
    findings = []
    ev_tag, ev_branch, ev_503, ev_504, ev_505, ev_506 = ([] for _ in range(6))

    for i, line in enumerate(text.splitlines(), 1):
        m = _USES_RE.match(line)
        if not m:
            continue
        ref = m.group(1).strip()
        if ref.startswith("./") or ref.startswith("docker://"):
            continue
        if "@" not in ref:
            ev_branch.append(f"line {i}: uses: {ref} (no ref)")
            continue
        _, version = ref.rsplit("@", 1)
        if _SHA_RE.match(version):
            continue
        if version.lower() in _MUTABLE_REFS:
            ev_branch.append(f"line {i}: uses: {ref}")
        else:
            ev_tag.append(f"line {i}: uses: {ref}")

    lines = text.splitlines()
    has_priv = any(t in text for t in _PRIVILEGED_TRIGGERS)
    head_markers = [ln for ln in lines if ("pull_request.head" in ln or "github.head_ref" in ln)]
    if has_priv and head_markers:
        ev_503 = [f"line {i}: {ln.strip()}" for i, ln in enumerate(lines, 1) if ("pull_request.head" in ln or "github.head_ref" in ln) or any(t in ln for t in _PRIVILEGED_TRIGGERS)][:6]

    for i, line in enumerate(lines, 1):
        if _WRITE_ALL_RE.search(line):
            ev_504.append(f"line {i}: {line.strip()}")
        if _PIPE_SHELL_RE.search(line) or _PIPE_IEX_RE.search(line):
            ev_505.append(f"line {i}: {line.strip()}")
        if _NPM_INSTALL_RE.search(line) and "--ignore-scripts" not in line and not re.search(r"\bnpm\s+(?:install|i)\b[^\n]*?\s(?:-g|--global)\b", line):
            ev_506.append(f"line {i}: {line.strip()}")

    if ev_tag:
        findings.append(finding_from_catalog(_CAT["HY-501"], rel, f"{len(ev_tag)} action(s) pinned to a tag instead of a commit SHA", ev_tag[:10]))
    if ev_branch:
        findings.append(finding_from_catalog(_CAT["HY-502"], rel, f"{len(ev_branch)} action(s) pinned to a mutable branch or no ref", ev_branch[:10]))
    if ev_503:
        findings.append(finding_from_catalog(_CAT["HY-503"], rel, "privileged trigger mentions the untrusted PR head", ev_503))
    if ev_504:
        findings.append(finding_from_catalog(_CAT["HY-504"], rel, "permissions: write-all", ev_504))
    if ev_505:
        findings.append(finding_from_catalog(_CAT["HY-505"], rel, f"{len(ev_505)} remote script piped to a shell", ev_505[:10]))
    if ev_506:
        findings.append(finding_from_catalog(_CAT["HY-506"], rel, f"{len(ev_506)} step(s) run npm install instead of npm ci --ignore-scripts", ev_506[:10]))
    return findings


def check_engines_npm(rel: str, data_json: dict) -> list:
    """HY-507 — engines.npm missing or below 12."""
    engines = data_json.get("engines") if isinstance(data_json.get("engines"), dict) else {}
    npm_spec = engines.get("npm")
    if not isinstance(npm_spec, str) or not npm_spec.strip():
        return [finding_from_catalog(_CAT["HY-507"], rel, "engines.npm is not declared (npm 12+ skips preinstall hooks by default)", ["engines.npm: (missing)"])]
    m = re.search(r"(\d+)", npm_spec)
    if m and int(m.group(1)) < 12:
        return [finding_from_catalog(_CAT["HY-507"], rel, f"engines.npm is below 12 ({npm_spec})", [f"engines.npm: {npm_spec}"])]
    return []


def advice_no_npmrc() -> list:
    """HY-508 — no project .npmrc at all (info)."""
    return [finding_from_catalog(_CAT["HY-508"], ".npmrc", "No project .npmrc with ignore-scripts=true", [".npmrc: (missing)"])]
