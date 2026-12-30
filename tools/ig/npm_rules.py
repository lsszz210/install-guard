"""NM rules — npm manifest (package.json) checks."""

from __future__ import annotations

import re
from urllib.parse import urlsplit

from . import catalog, data, typosquat
from .models import Finding, finding_from_catalog

_CAT = catalog.RULE_INDEX

_FETCH_RES = [(re.compile(p), label) for p, label in data.SCRIPT_FETCH_PATTERNS]
_CRED_RES = [(re.compile(p), label) for p, label in data.SCRIPT_CREDENTIAL_PATTERNS]
_BLOB_RE = re.compile(r"[A-Za-z0-9+/=]{120,}|[0-9a-fA-F]{120,}")

_DEP_BLOCKS = ("dependencies", "devDependencies", "optionalDependencies")
_ALL_NAME_BLOCKS = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")
_WILDCARDS = {"", "*", "latest", "x", "X", ">=0.0.0", ">=0.0.0-0"}


def host_of(url: str) -> str:
    """Hostname of a URL string ('' when it cannot be parsed)."""
    s = str(url).strip().strip('"').strip("'")
    if not s:
        return ""
    if "://" not in s and not s.startswith("//"):
        s = "//" + s
    try:
        return (urlsplit(s).hostname or "").lower()
    except ValueError:
        return ""


def _dep_blocks(data_json: dict):
    for block in _DEP_BLOCKS:
        deps = data_json.get(block)
        if isinstance(deps, dict):
            for name in sorted(deps):
                val = deps[name]
                if isinstance(val, str):
                    yield block, name, val


def _flatten_overrides(obj, prefix=""):
    if isinstance(obj, dict):
        for key in sorted(obj):
            val = obj[key]
            if isinstance(val, str):
                yield f"{prefix}{key}", val
            elif isinstance(val, dict):
                yield from _flatten_overrides(val, f"{prefix}{key}.")
    elif isinstance(obj, str):
        yield prefix.rstrip("."), obj


def _alias_target(value: str) -> str:
    """Package name a `npm:<target>@<version>` alias installs."""
    rest = value[len("npm:"):].strip()
    if rest.startswith("@"):
        idx = rest.find("@", 1)
        return rest if idx == -1 else rest[:idx]
    idx = rest.rfind("@")
    return rest if idx <= 0 else rest[:idx]


def check_manifest(rel: str, data_json: dict) -> list:
    """Apply NM-101..NM-112 to one package.json object."""
    findings = []
    if not isinstance(data_json, dict):
        return findings

    scripts = data_json.get("scripts") if isinstance(data_json.get("scripts"), dict) else {}

    # NM-101 — lifecycle scripts present.
    lifecycle = [(k, scripts[k]) for k in data.NPM_LIFECYCLE_KEYS if isinstance(scripts.get(k), str) and scripts[k].strip()]
    if lifecycle:
        findings.append(
            finding_from_catalog(
                _CAT["NM-101"],
                rel,
                f"{len(lifecycle)} install-time lifecycle script(s): " + ", ".join(k for k, _ in lifecycle),
                [f"scripts.{k} = {v}" for k, v in lifecycle],
            )
        )

    # NM-102 — remote code in a lifecycle script.
    hits_102 = []
    hits_103 = []
    for key, val in lifecycle:
        matched = sorted({label for rx, label in _FETCH_RES if rx.search(val)})
        if matched:
            hits_102.append((key, val, matched))
        cred = sorted({label for rx, label in _CRED_RES if rx.search(val)})
        if cred:
            hits_103.append((key, val, cred))
    if hits_102:
        tokens = sorted({t for _, _, m in hits_102 for t in m})
        findings.append(
            finding_from_catalog(
                _CAT["NM-102"],
                rel,
                f"{len(hits_102)} lifecycle script(s) fetch or execute remote code ({', '.join(tokens[:6])})",
                [f"scripts.{k}: {v}" for k, v, _ in hits_102],
            )
        )
    if hits_103:
        tokens = sorted({t for _, _, m in hits_103 for t in m})
        findings.append(
            finding_from_catalog(
                _CAT["NM-103"],
                rel,
                f"{len(hits_103)} lifecycle script(s) reference credential paths or tokens ({', '.join(tokens[:5])})",
                [f"scripts.{k}: {v}" for k, v, _ in hits_103],
            )
        )

    # NM-104 / NM-105 / NM-106 / NM-109 — dependency specifiers.
    ev_104, ev_105, ev_106, ev_109 = [], [], [], []
    for block, name, val in _dep_blocks(data_json):
        low = val.strip().lower()
        if low.startswith(data.GIT_URL_SPEC_PREFIXES):
            ev_104.append(f"{block}.{name}: {val}")
        elif low.startswith("file:") or low.startswith("link:"):
            ev_105.append(f"{block}.{name}: {val}")
        if val.strip() in _WILDCARDS:
            ev_106.append(f"{block}.{name}: {val!r}")
        if low.startswith("npm:"):
            target = _alias_target(val)
            if target.lower() != name.lower():
                ev_109.append(f"{block}.{name}: {val} → installs {target}")
    if ev_104:
        findings.append(finding_from_catalog(_CAT["NM-104"], rel, f"{len(ev_104)} git/URL dependency specifier(s)", ev_104))
    if ev_105:
        findings.append(finding_from_catalog(_CAT["NM-105"], rel, f"{len(ev_105)} local path dependency specifier(s)", ev_105))
    if ev_106:
        findings.append(finding_from_catalog(_CAT["NM-106"], rel, f"{len(ev_106)} wildcard/latest version range(s)", ev_106))
    if ev_109:
        findings.append(finding_from_catalog(_CAT["NM-109"], rel, f"{len(ev_109)} npm: alias dependency(ies) to a different package ({ev_109[0]})", ev_109))

    # NM-107 / NM-108 — typosquat / combosquat dependency names.
    ev_107, ev_108 = [], []
    seen = set()
    for block in _ALL_NAME_BLOCKS:
        deps = data_json.get(block)
        if not isinstance(deps, dict):
            continue
        for name in sorted(deps):
            if name in seen:
                continue
            seen.add(name)
            for hit in typosquat.classify(name, "npm"):
                line = f"{block}.{name} — {typosquat.describe(hit)}"
                if hit["kind"] in ("typo1", "sep_variant"):
                    ev_107.append(line)
                else:
                    ev_108.append(line)
    if ev_107:
        findings.append(finding_from_catalog(_CAT["NM-107"], rel, f"{len(ev_107)} typosquat dependency name(s)", ev_107[:12]))
    if ev_108:
        findings.append(finding_from_catalog(_CAT["NM-108"], rel, f"{len(ev_108)} near-miss or combosquat dependency name(s)", ev_108[:12]))

    # NM-110 — long encoded blob in any script.
    ev_110 = []
    for key in sorted(scripts):
        val = scripts[key]
        if isinstance(val, str) and _BLOB_RE.search(val):
            ev_110.append(f"scripts.{key}: {val}")
    if ev_110:
        findings.append(finding_from_catalog(_CAT["NM-110"], rel, f"{len(ev_110)} script(s) contain a long base64/hex blob", ev_110))

    # NM-111 — publishConfig.registry.
    pub = data_json.get("publishConfig")
    if isinstance(pub, dict) and isinstance(pub.get("registry"), str) and pub["registry"].strip():
        host = host_of(pub["registry"])
        if host and host not in data.NPM_OFFICIAL_HOSTS:
            findings.append(
                finding_from_catalog(
                    _CAT["NM-111"], rel,
                    f"publishConfig.registry points to {host}",
                    [f"publishConfig.registry: {pub['registry']}"],
                )
            )

    # NM-112 — overrides / resolutions redirects.
    ev_112 = []
    for key in ("overrides", "resolutions"):
        node = data_json.get(key)
        if node is None:
            continue
        for path, val in _flatten_overrides(node):
            low = val.strip().lower()
            if low.startswith(data.GIT_URL_SPEC_PREFIXES) or low.startswith(("file:", "link:")):
                ev_112.append(f"{key}.{path}: {val}")
    if ev_112:
        findings.append(finding_from_catalog(_CAT["NM-112"], rel, f"{len(ev_112)} override/resolution target(s) redirect to git, URL or a local path", ev_112))

    return findings


def manifest_dependency_names(data_json: dict) -> list:
    """All dependency names declared in package.json (for lockfile cross-checks)."""
    names = []
    for block in _DEP_BLOCKS:
        deps = data_json.get(block)
        if isinstance(deps, dict):
            names.extend(deps.keys())
    return sorted(set(names))
