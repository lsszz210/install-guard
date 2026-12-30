"""PY rules — Python dependency file checks (requirements, pyproject, setup.py, pip config)."""

from __future__ import annotations

import re

from . import catalog, data, typosquat
from .models import finding_from_catalog
from .npm_rules import host_of

_CAT = catalog.RULE_INDEX

_NAME_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)")
_PIN_RE = re.compile(r"===?")
_URL_PREFIXES = ("git+", "hg+", "svn+", "bzr+", "http://", "https://", "file://")
_SETUP_PY_PATTERNS = (
    (r"\bimport\s+subprocess\b|\bfrom\s+subprocess\b|\bsubprocess\.", "subprocess"),
    (r"os\.system\s*\(", "os.system"),
    (r"os\.popen\s*\(", "os.popen"),
    (r"\bimport\s+urllib\b|\bfrom\s+urllib\b|\burllib\.", "urllib"),
    (r"\bimport\s+requests\b|\bfrom\s+requests\b|\brequests\.(?:get|post|put|delete|head|request|Session)\b", "requests"),
    (r"\bimport\s+socket\b|\bfrom\s+socket\b|\bsocket\.socket\b", "socket"),
    (r"http\.client", "http.client"),
    (r"(?<![\w.])eval\s*\(", "eval("),
    (r"(?<![\w.])exec\s*\(", "exec("),
    (r"__import__", "__import__"),
    (r"\bcmdclass\b", "cmdclass"),
)


def _strip_comment(line: str) -> str:
    s = line.strip()
    if not s or s.startswith("#"):
        return ""
    # Keep URL fragments (#egg=...) — only drop a comment introduced after whitespace.
    idx = s.find(" #")
    if idx != -1:
        s = s[:idx]
    return s.strip()


def _logical_lines(text: str) -> list:
    """Join backslash continuations into logical lines."""
    out, buf = [], ""
    for raw in text.splitlines():
        line = raw.rstrip()
        if line.endswith("\\"):
            buf += line[:-1] + " "
            continue
        buf += line
        out.append(buf)
        buf = ""
    if buf:
        out.append(buf)
    return out


def _check_spec_string(rel: str, spec: str, source: str, acc: dict):
    """Classify one requirement spec string (from requirements or pyproject)."""
    s = spec.strip()
    if not s:
        return
    low = s.lower()
    if low.startswith(_URL_PREFIXES) or " @ " in s and ("://" in s or low.split("@")[-1].strip().startswith(_URL_PREFIXES)):
        acc["PY-403"].append(f"{source}: {s}")
        return
    if low.startswith(("./", "../", "/", "~")):
        if not low.startswith("./"):
            acc["PY-403"].append(f"{source}: {s}")
        return
    marker = s.split(";", 1)[0].strip()
    m = _NAME_RE.match(marker)
    if not m:
        return
    name = m.group(1)
    if " @ " in marker or marker[len(name):].strip().startswith("@"):
        acc["PY-403"].append(f"{source}: {s}")
        return
    if not _PIN_RE.search(marker):
        acc["PY-404"].append(f"{source}: {s}")
    for hit in typosquat.classify(name, "pypi"):
        line = f"{source}: {s} — {typosquat.describe(hit)}"
        if hit["kind"] in ("typo1", "sep_variant"):
            acc["PY-405"].append(line)
        else:
            acc["PY-406"].append(line)


def _check_index_options(acc: dict, source: str, opt: str, value: str):
    """Shared handling for index/trusted-host/find-links options."""
    opt = opt.lower()
    vals = value.split() if opt in ("--extra-index-url", "--index-url", "--trusted-host", "--find-links") else [value]
    if opt == "--extra-index-url":
        acc["PY-401"].append(f"{source}: --extra-index-url {value}")
    elif opt == "--index-url":
        host = host_of(value)
        if host and host not in data.PYPI_OFFICIAL_HOSTS:
            acc["PY-402"].append(f"{source}: --index-url {value} (host {host})")
    elif opt == "--trusted-host":
        acc["PY-408"].append(f"{source}: --trusted-host {value}")
    elif opt == "--find-links":
        for v in vals:
            if v.lower().startswith(("http://", "https://")):
                acc["PY-409"].append(f"{source}: --find-links {v}")


def check_requirements(rel: str, text: str) -> list:
    acc = {k: [] for k in ("PY-401", "PY-402", "PY-403", "PY-404", "PY-405", "PY-406", "PY-408", "PY-409")}
    for raw in _logical_lines(text):
        line = _strip_comment(raw)
        if not line:
            continue
        # Split option=value form.
        if line.startswith("-"):
            parts = line.split(None, 1)
            opt = parts[0]
            val = parts[1].strip() if len(parts) > 1 else ""
            if "=" in opt and not opt.startswith("--find-links") and not opt.startswith("--trusted-host"):
                opt, val = opt.split("=", 1)
            if opt in ("-e", "--editable"):
                low = val.lower()
                if low.startswith(_URL_PREFIXES):
                    acc["PY-403"].append(f"{rel}: {line}")
                elif low.startswith(("../", "/", "~")) or low.startswith("file:"):
                    acc["PY-403"].append(f"{rel}: {line}")
                continue
            if opt == "-i":
                opt = "--index-url"
            elif opt == "-f":
                opt = "--find-links"
            if opt in ("--extra-index-url", "--index-url", "--trusted-host", "--find-links"):
                _check_index_options(acc, rel, opt, val)
            continue
        _check_spec_string(rel, line, rel, acc)
    return _acc_to_findings(rel, acc, "requirement(s)")


def check_pip_conf(rel: str, text: str) -> list:
    acc = {k: [] for k in ("PY-401", "PY-402", "PY-403", "PY-404", "PY-405", "PY-406", "PY-408", "PY-409")}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ";", "[")):
            continue
        if "=" not in line and ":" not in line:
            continue
        if "=" in line:
            key, val = line.split("=", 1)
        else:
            key, val = line.split(":", 1)
        key, val = key.strip().lower(), val.strip()
        if key == "extra-index-url":
            acc["PY-401"].append(f"{rel}: extra-index-url = {val}")
        elif key == "index-url":
            host = host_of(val)
            if host and host not in data.PYPI_OFFICIAL_HOSTS:
                acc["PY-402"].append(f"{rel}: index-url = {val} (host {host})")
        elif key == "trusted-host":
            acc["PY-408"].append(f"{rel}: trusted-host = {val}")
        elif key == "find-links":
            if val.lower().startswith(("http://", "https://")):
                acc["PY-409"].append(f"{rel}: find-links = {val}")
    return _acc_to_findings(rel, acc, "config line(s)")


def check_pyproject(rel: str, text: str) -> list:
    acc = {k: [] for k in ("PY-401", "PY-402", "PY-403", "PY-404", "PY-405", "PY-406", "PY-408", "PY-409")}
    try:
        import tomllib

        doc = tomllib.loads(text)
    except Exception:
        return []
    project = doc.get("project") if isinstance(doc.get("project"), dict) else {}
    groups = []
    deps = project.get("dependencies")
    if isinstance(deps, list):
        groups.extend(deps)
    optional = project.get("optional-dependencies")
    if isinstance(optional, dict):
        for key in sorted(optional):
            if isinstance(optional[key], list):
                groups.extend(optional[key])
    for spec in groups:
        if isinstance(spec, str):
            _check_spec_string(rel, spec, f"{rel} [project]", acc)
    return _acc_to_findings(rel, acc, "dependency spec(s)", pyproject=True)


def check_setup_py(rel: str, text: str) -> list:
    compiled = [(re.compile(p), label) for p, label in _SETUP_PY_PATTERNS]
    matched = sorted({label for rx, label in compiled if rx.search(text)})
    findings = []
    if matched:
        evidence = []
        for i, line in enumerate(text.splitlines(), 1):
            if any(rx.search(line) for rx, _ in compiled):
                evidence.append(f"line {i}: {line.strip()}")
            if len(evidence) >= 6:
                break
        findings.append(
            finding_from_catalog(
                _CAT["PY-407"], rel,
                f"setup.py uses build-time code primitives ({', '.join(matched[:6])})",
                evidence or matched,
            )
        )
    return findings


def _acc_to_findings(rel: str, acc: dict, noun: str, pyproject: bool = False) -> list:
    findings = []
    if acc["PY-401"]:
        findings.append(finding_from_catalog(_CAT["PY-401"], rel, f"{len(acc['PY-401'])} extra-index-url setting(s) (dependency confusion vector)", acc["PY-401"][:10]))
    if acc["PY-402"]:
        findings.append(finding_from_catalog(_CAT["PY-402"], rel, f"{len(acc['PY-402'])} index-url setting(s) point to a non-PyPI host", acc["PY-402"][:10]))
    if acc["PY-403"]:
        findings.append(finding_from_catalog(_CAT["PY-403"], rel, f"{len(acc['PY-403'])} git/URL/out-of-tree {noun}", acc["PY-403"][:10]))
    if acc["PY-404"]:
        findings.append(finding_from_catalog(_CAT["PY-404"], rel, f"{len(acc['PY-404'])} unpinned {noun}", acc["PY-404"][:10]))
    if acc["PY-405"]:
        findings.append(finding_from_catalog(_CAT["PY-405"], rel, f"{len(acc['PY-405'])} typosquat PyPI {noun}", acc["PY-405"][:10]))
    if acc["PY-406"]:
        findings.append(finding_from_catalog(_CAT["PY-406"], rel, f"{len(acc['PY-406'])} near-miss or combosquat PyPI {noun}", acc["PY-406"][:10]))
    if acc["PY-408"]:
        findings.append(finding_from_catalog(_CAT["PY-408"], rel, f"{len(acc['PY-408'])} trusted-host setting(s)", acc["PY-408"][:10]))
    if acc["PY-409"]:
        findings.append(finding_from_catalog(_CAT["PY-409"], rel, f"{len(acc['PY-409'])} find-links URL setting(s)", acc["PY-409"][:10]))
    return findings
