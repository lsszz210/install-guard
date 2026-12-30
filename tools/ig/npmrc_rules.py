"""NC rules — project .npmrc checks."""

from __future__ import annotations

from . import catalog, data, files
from .models import finding_from_catalog
from .npm_rules import host_of

_CAT = catalog.RULE_INDEX

_AUTH_KEYS = ("_authtoken", "_auth", "_password", ":password")


def parse_npmrc(text: str) -> list:
    """Return [(lineno, key, value, raw_line)] for non-empty, non-comment lines."""
    rows = []
    for i, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", ";")):
            continue
        if "=" in stripped:
            key, value = stripped.split("=", 1)
            rows.append((i, key.strip(), value.strip(), stripped))
        else:
            rows.append((i, stripped, "", stripped))
    return rows


def check_npmrc(rel: str, text: str) -> list:
    findings = []
    rows = parse_npmrc(text)

    auth_hits, reg_hits, scoped_hits, http_hits = [], [], [], []
    strict_ssl, onload, always_auth, audit_false = [], [], [], []
    ignore_scripts_true = False
    third_party_host = False

    for _, key, value, raw in rows:
        kl = key.lower()
        vl = value.lower()
        masked = files.mask_text(raw)

        if any(kl.endswith(suffix) or kl == suffix.lstrip(":") for suffix in _AUTH_KEYS):
            is_env_placeholder = "${" in value or value.startswith("$")
            if value and not is_env_placeholder:
                auth_hits.append(masked)
            continue

        if kl == "registry":
            host = host_of(value)
            if vl.startswith("http://"):
                http_hits.append(masked)
            if host and host not in data.NPM_OFFICIAL_HOSTS:
                reg_hits.append(masked)
                third_party_host = True
            continue

        if kl.endswith(":registry"):
            host = host_of(value)
            if vl.startswith("http://"):
                http_hits.append(masked)
            if host and host not in data.NPM_OFFICIAL_HOSTS:
                scoped_hits.append(masked)
                third_party_host = True
            continue

        if kl == "strict-ssl" and vl == "false":
            strict_ssl.append(masked)
            continue
        if kl == "onload-script" and value:
            onload.append(masked)
            continue
        if kl == "always-auth" and vl == "true":
            always_auth.append(masked)
            continue
        if kl == "audit" and vl == "false":
            audit_false.append(masked)
            continue
        if kl == "ignore-scripts" and vl == "true":
            ignore_scripts_true = True

    if auth_hits:
        findings.append(finding_from_catalog(_CAT["NC-201"], rel, f"{len(auth_hits)} literal auth token/password line(s) in .npmrc (masked)", auth_hits))
    if reg_hits:
        findings.append(finding_from_catalog(_CAT["NC-202"], rel, f"registry points to a non-npmjs host ({len(reg_hits)} line(s))", reg_hits))
    if scoped_hits:
        findings.append(finding_from_catalog(_CAT["NC-203"], rel, f"{len(scoped_hits)} scoped registry line(s) point to a non-npmjs host", scoped_hits))
    if strict_ssl:
        findings.append(finding_from_catalog(_CAT["NC-204"], rel, "strict-ssl=false", strict_ssl))
    if onload:
        findings.append(finding_from_catalog(_CAT["NC-205"], rel, "onload-script is set", onload))
    if http_hits:
        findings.append(finding_from_catalog(_CAT["NC-206"], rel, f"{len(http_hits)} registry URL(s) use cleartext http://", http_hits))
    if always_auth and third_party_host:
        findings.append(finding_from_catalog(_CAT["NC-207"], rel, "always-auth=true with a third-party registry host", always_auth))
    if audit_false:
        findings.append(finding_from_catalog(_CAT["NC-208"], rel, "audit=false disables install-time advisories", audit_false))
    if not ignore_scripts_true:
        findings.append(finding_from_catalog(_CAT["NC-209"], rel, ".npmrc exists but does not set ignore-scripts=true", ["ignore-scripts: (not set)"]))

    return findings
