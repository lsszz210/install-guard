"""Directory scan orchestration for `install-guard scan`."""

from __future__ import annotations

import os
import re

from . import data, files, hygiene_rules, lockfile_rules, npm_rules, npmrc_rules, python_rules
from .models import Finding, ScanResult, finding_from_catalog, sort_findings
from . import catalog

_CAT = catalog.RULE_INDEX


def scan_dir(root: str) -> ScanResult:
    """Scan one repository root (static, offline, read-only)."""
    root = os.path.abspath(root)
    res = ScanResult(path=root)
    stats = {"manifests": 0, "lockfiles": [], "python_files": [], "workflows": []}

    # ---- package.json files (root + workspace subdirs, depth 2) -----------
    manifests = []  # (rel, json)
    pkg_files = files.find_files(root, lambda rel, name: name == "package.json", max_depth=2, limit=20)
    for rel in pkg_files:
        data_json, err = files.load_json(os.path.join(root, rel))
        if err:
            res.notes.append(f"{rel}: skipped ({err})")
            continue
        res.files_read.append(rel)
        manifests.append((rel, data_json))
        res.findings.extend(npm_rules.check_manifest(rel, data_json))
        res.findings.extend(hygiene_rules.check_engines_npm(rel, data_json))
    stats["manifests"] = len(manifests)

    # ---- project .npmrc -----------------------------------------------------
    npmrc_path = os.path.join(root, ".npmrc")
    npmrc_text = files.read_text(npmrc_path)
    if npmrc_text is not None:
        res.files_read.append(".npmrc")
        res.findings.extend(npmrc_rules.check_npmrc(".npmrc", npmrc_text))
    elif manifests:
        # Only an npm project gets the .npmrc recommendation.
        res.findings.extend(hygiene_rules.advice_no_npmrc())

    # ---- lockfiles at the project root -------------------------------------
    entries = None
    lock_found = False
    for name in data.LOCKFILE_NAMES:
        path = os.path.join(root, name)
        if not os.path.isfile(path):
            continue
        lock_found = True
        lock, err = files.load_json(path)
        if err or not isinstance(lock, dict):
            res.notes.append(f"{name}: skipped ({err or 'not a JSON object'})")
            continue
        res.files_read.append(name)
        stats["lockfiles"].append(name)
        entries = lockfile_rules.parse_npm_lock(lock)
        res.findings.extend(lockfile_rules.check_entries(name, entries))
    for name in data.OTHER_NPM_LOCKFILES:
        path = os.path.join(root, name)
        if not os.path.isfile(path):
            continue
        lock_found = True
        text = files.read_text(path)
        if text is None:
            res.notes.append(f"{name}: skipped (unreadable)")
            continue
        res.files_read.append(name)
        stats["lockfiles"].append(name)
        if name.endswith(".yaml"):
            res.findings.extend(lockfile_rules.scan_pnpm_lock(name, text))
        else:
            res.findings.extend(lockfile_rules.scan_yarn_lock(name, text))

    # Root manifest <-> lockfile cross-checks (LK-307, LK-310).
    root_manifest = next((d for rel, d in manifests if rel == "package.json"), None)
    if isinstance(root_manifest, dict):
        dep_names = npm_rules.manifest_dependency_names(root_manifest)
        if dep_names and not lock_found:
            res.findings.append(
                finding_from_catalog(
                    _CAT["LK-307"], "package.json",
                    f"{len(dep_names)} dependencies declared but no lockfile is committed",
                    [f"dependencies: {', '.join(dep_names[:8])}"],
                )
            )
        elif dep_names and entries is not None:
            missing = lockfile_rules.missing_manifest_deps(dep_names, entries)
            if missing:
                res.findings.append(
                    finding_from_catalog(
                        _CAT["LK-310"], "package.json",
                        f"{len(missing)} declared dependency(ies) not found in the lockfile: {', '.join(missing[:10])}",
                        [f"missing from lockfile: {', '.join(missing[:10])}"],
                    )
                )

    # ---- Python dependency files -------------------------------------------
    req_files = files.find_files(
        root, lambda rel, name: bool(re.match(r"^requirements.*\.txt$", name, re.IGNORECASE)), max_depth=2, limit=20
    )
    for rel in req_files:
        text = files.read_text(os.path.join(root, rel))
        if text is None:
            continue
        res.files_read.append(rel)
        stats["python_files"].append(rel)
        res.findings.extend(python_rules.check_requirements(rel, text))

    pyproject_files = files.find_files(root, lambda rel, name: name == "pyproject.toml", max_depth=2, limit=10)
    for rel in pyproject_files:
        text = files.read_text(os.path.join(root, rel))
        if text is None:
            continue
        res.files_read.append(rel)
        stats["python_files"].append(rel)
        res.findings.extend(python_rules.check_pyproject(rel, text))

    setup_files = files.find_files(root, lambda rel, name: name == "setup.py", max_depth=2, limit=10)
    for rel in setup_files:
        text = files.read_text(os.path.join(root, rel))
        if text is None:
            continue
        res.files_read.append(rel)
        stats["python_files"].append(rel)
        res.findings.extend(python_rules.check_setup_py(rel, text))

    pip_conf_files = files.find_files(
        root, lambda rel, name: name.lower() in ("pip.conf", "pip.ini"), max_depth=2, limit=10
    )
    for rel in pip_conf_files:
        text = files.read_text(os.path.join(root, rel))
        if text is None:
            continue
        res.files_read.append(rel)
        stats["python_files"].append(rel)
        res.findings.extend(python_rules.check_pip_conf(rel, text))

    # ---- GitHub Actions workflows ------------------------------------------
    wf_files = files.find_files(
        root,
        lambda rel, name: rel.replace(os.sep, "/").startswith(".github/workflows/") and name.lower().endswith((".yml", ".yaml")),
        max_depth=3,
        limit=30,
    )
    for rel in wf_files:
        text = files.read_text(os.path.join(root, rel))
        if text is None:
            continue
        res.files_read.append(rel)
        stats["workflows"].append(rel)
        res.findings.extend(hygiene_rules.check_workflow(rel, text))

    res.stats = stats
    res.findings = sort_findings(res.findings)
    return res
