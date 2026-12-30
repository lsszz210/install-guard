"""`namecheck` — offline name-level check for one package you are about to install."""

from __future__ import annotations

from . import typosquat

_SEVERITY = {"sep_variant": "high", "typo1": "high", "typo2": "medium", "combosquat": "medium"}

_RECIPE_NPM = (
    "npm view {name} name version dist-tags scripts repository.url maintainers time.modified",
    "npm install --ignore-scripts {name}",
    "npm rebuild {name}   # only after reading the package's preinstall/install/postinstall scripts",
    "inspect the new lockfile entries (install-guard diff --before <old> --after <new>)",
)
_RECIPE_PYPI = (
    "pip download --no-deps --no-binary :all: {name} -d ./review   # read setup.py / build hooks before building",
    "pip install --no-deps --no-build-isolation {name}   # after review",
    "check the project links, owner and release history on pypi.org before installing",
)


def safe_install_recipe(name: str, ecosystem: str) -> list:
    tmpl = _RECIPE_PYPI if ecosystem in ("pypi", "pip", "python") else _RECIPE_NPM
    return [line.format(name=name) for line in tmpl]


def check_name(name: str, ecosystem: str = "npm") -> dict:
    """Return a deterministic name-check result dict for one package name."""
    eco = "pypi" if ecosystem in ("pypi", "pip", "python") else "npm"
    clean = name.strip()
    if eco == "pypi":
        normalized = typosquat.normalize_pypi(clean)
    else:
        normalized = clean.lower()
    hits = typosquat.classify(clean, eco)
    flags = [
        {
            "kind": h["kind"],
            "target": h["target"],
            "distance": h["distance"],
            "severity": _SEVERITY.get(h["kind"], "medium"),
            "description": typosquat.describe(h),
        }
        for h in hits
    ]
    return {
        "name": clean,
        "ecosystem": eco,
        "normalized": normalized,
        "verdict": "NAME FLAG" if flags else "NO NAME FLAG",
        "flags": flags,
        "recipe": safe_install_recipe(clean, eco),
        "note": "Offline name check only: it cannot confirm the package's runtime behavior, owner or release history.",
    }


def render_text(result: dict) -> str:
    lines = [
        f"Package: {result['name']} ({result['ecosystem']})",
        f"Normalized: {result['normalized']}",
        f"Verdict: {result['verdict']}",
    ]
    if result["flags"]:
        lines.append("Flags:")
        for f in result["flags"]:
            lines.append(f"  - [{f['severity']}] {f['kind']}: {f['description']}")
    else:
        lines.append("Flags: none (no close misspelling of a top package in the bundled list)")
    lines.append("")
    lines.append("Safe install recipe:")
    for i, step in enumerate(result["recipe"], 1):
        lines.append(f"  {i}. {step}")
    lines.append("")
    lines.append(result["note"])
    return "\n".join(lines)
