"""Offline name-level typosquat analysis.

A package name is compared with a bundled list of the most-downloaded packages
of its ecosystem. Only names are compared — no registry is contacted, so a
"CLEAR" result for a name means "no name-level red flag", not "safe package".
"""

from __future__ import annotations

import re

from . import data

_SEP_RE = re.compile(r"[-_.]+")

# Severity mapping used by both the manifest rules and the namecheck command.
KIND_TO_RULE = {
    "sep_variant": "NM-107",
    "typo1": "NM-107",
    "typo2": "NM-108",
    "combosquat": "NM-108",
}
KIND_TO_PYPI_RULE = {
    "sep_variant": "PY-405",
    "typo1": "PY-405",
    "typo2": "PY-406",
    "combosquat": "PY-406",
}


def normalize_pypi(name: str) -> str:
    """PEP 503 normalization: lowercase and collapse runs of -, _, . to '-'."""
    return _SEP_RE.sub("-", name).lower()


_NPM_SET = frozenset(n.lower() for n in data.TOP_NPM)
_NPM_SCOPED_SET = frozenset(n.lower() for n in data.TOP_NPM_SCOPED)
_PYPI_RAW_SET = frozenset(n.lower() for n in data.TOP_PYPI)
_PYPI_NORM = {normalize_pypi(n): n for n in data.TOP_PYPI}
_PYPI_NORM_SET = frozenset(_PYPI_NORM)


def damerau_levenshtein(a: str, b: str) -> int:
    """Optimal string alignment distance (adjacent transposition costs 1)."""
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    prev2 = None
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        cur = [i] + [0] * lb
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            if (
                i > 1
                and j > 1
                and a[i - 1] == b[j - 2]
                and a[i - 2] == b[j - 1]
            ):
                cur[j] = min(cur[j], prev2[j - 2] + 1)
        prev2 = prev
        prev = cur
    return prev[lb]


def _split_npm(name: str):
    """Return (scope_or_None, package_part) for an npm name."""
    s = name.strip()
    if s.startswith("@") and "/" in s:
        scope, pkg = s.split("/", 1)
        return scope.lower(), pkg.lower()
    return None, s.lower()


def _typo_hits(pkg: str, tops, sep_variant: bool, raw_value: str = "") -> list:
    """Compare one normalized name against a top-name set."""
    hits = []
    if sep_variant:
        raw_lower = raw_value.lower()
        if raw_lower != pkg and pkg in tops:
            hits.append({"kind": "sep_variant", "target": tops[pkg] if isinstance(tops, dict) else pkg, "distance": 0})
            return hits
    top_names = list(tops.keys()) if isinstance(tops, dict) else list(tops)
    if pkg in tops:
        return []
    best = []
    for t in top_names:
        if abs(len(pkg) - len(t)) <= 1 and len(pkg) >= 4:
            d = damerau_levenshtein(pkg, t)
            if d == 1:
                best.append({"kind": "typo1", "target": t, "distance": 1})
    if best:
        best.sort(key=lambda h: (len(h["target"]), h["target"]))
        return best
    if len(pkg) >= 10:
        for t in top_names:
            if abs(len(pkg) - len(t)) <= 2:
                d = damerau_levenshtein(pkg, t)
                if d == 2:
                    best.append({"kind": "typo2", "target": t, "distance": 2})
        if best:
            best.sort(key=lambda h: (len(h["target"]), h["target"]))
            return best
    return []


def classify(name: str, ecosystem: str = "npm") -> list:
    """Classify a package name.

    Returns a list of hit dicts ``{"kind", "target", "distance"}``; an empty
    list means no name-level red flag (exact top-package match or no close
    neighbour in the bundled list).
    """
    ecosystem = (ecosystem or "npm").lower()
    if ecosystem == "npm":
        raw = name.strip()
        scope, pkg = _split_npm(raw)
        if scope is None:
            if pkg in _NPM_SET:
                return []
        else:
            if raw.lower() in _NPM_SCOPED_SET:
                return []
            # A scoped package named @scope/<top> (e.g. @types/lodash) is normal.
        hits = _typo_hits(pkg, _NPM_SET, sep_variant=False)
        if not hits and pkg not in _NPM_SET:
            for suffix in data.COMBOSQUAT_SUFFIXES:
                if pkg.endswith(suffix):
                    base = pkg[: -len(suffix)]
                    if base in _NPM_SET:
                        hits.append({"kind": "combosquat", "target": base, "distance": 0})
                        break
        return hits

    if ecosystem in ("pypi", "pip", "python"):
        raw = name.strip()
        norm = normalize_pypi(raw)
        if raw.lower() in _PYPI_RAW_SET:
            return []
        if norm in _PYPI_NORM_SET:
            # raw != top spelling (e.g. python_dateutil) → separator variant
            return [{"kind": "sep_variant", "target": _PYPI_NORM[norm], "distance": 0}]
        hits = _typo_hits(norm, _PYPI_NORM, sep_variant=False)
        if not hits:
            for suffix in data.COMBOSQUAT_SUFFIXES:
                if norm.endswith(suffix):
                    base = norm[: -len(suffix)]
                    if base in _PYPI_NORM_SET:
                        hits.append({"kind": "combosquat", "target": _PYPI_NORM[base], "distance": 0})
                        break
        return hits

    raise ValueError(f"unknown ecosystem: {ecosystem}")


def describe(hit: dict) -> str:
    """Human wording for one hit."""
    k, t = hit["kind"], hit["target"]
    if k == "sep_variant":
        return f"separator variant of top package '{t}'"
    if k == "typo1":
        return f"1 edit from top package '{t}'"
    if k == "typo2":
        return f"2 edits from top package '{t}'"
    if k == "combosquat":
        return f"combosquat: top package '{t}' + suffix"
    return f"{k} of '{t}'"
