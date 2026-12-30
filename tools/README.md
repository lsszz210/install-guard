# Install Guard CLI (`tools/`)

Standard-library Python CLI that applies the same 48 rules as the plugin's
`install-audit` skill, deterministically. Python 3.11+ (`tomllib` for `pyproject.toml`).
No network, no subprocesses, no third-party packages.

```text
python3 install_guard.py scan --path <dir> [--format text|md|json] [--out <file>] [--fail-on critical|high|medium|low|never]
python3 install_guard.py namecheck --name <pkg> [--ecosystem npm|pypi] [--format text|json]
python3 install_guard.py diff --before <lock.json> --after <lock.json> [--format text|md|json] [--out <file>] [--fail-on ...]
python3 install_guard.py rules [--format text|json]
```

- Default `--fail-on` is `high`: exit 1 when a finding at or above that severity exists.
- Exit codes: 0 ok · 1 finding ≥ `--fail-on` · 2 usage/input error.
- `scan --format md` writes `Install Safety Report.md` (or `--out`); `diff --format md` writes
  `Install Safety Diff Report.md`.
- Evidence excerpts are clipped to 96 characters; credential values are masked with `****`.

## Package layout (`ig/`)

| Module | Role |
| --- | --- |
| `catalog.py` | the 48-rule catalogue (single source of truth) |
| `data.py` | top-package lists and pattern tables |
| `typosquat.py` | PEP 503 normalization, Damerau-Levenshtein, name classification |
| `files.py` | bounded reads, masking, deterministic walking |
| `npm_rules.py` | NM-101 … NM-112 (package.json) |
| `npmrc_rules.py` | NC-201 … NC-209 (.npmrc) |
| `lockfile_rules.py` | LK-301 … LK-309 + pnpm/yarn parsers + manifest cross-check |
| `python_rules.py` | PY-401 … PY-409 (requirements, pip.conf, pyproject, setup.py) |
| `hygiene_rules.py` | HY-501 … HY-508 (workflows, engines, no-.npmrc advice) |
| `scan.py` | directory scan orchestration |
| `pkgcheck.py` | namecheck (single package) |
| `diff.py` | lockfile diff |
| `models.py` | Finding/ScanResult, weights, score, verdict, sorting |
| `score.py` | summary block shared by reports |
| `report.py` | text / Markdown / JSON renderers |
| `cli.py` | argparse entry point |

## Examples

- `examples/risky-npm/` — package.json + .npmrc with 19 findings (BLOCK, 0/100)
- `examples/clean-npm/` — clean project with lockfile (CLEAR, 100/100)
- `examples/python-risky/` — requirements.txt + setup.py (BLOCK, 39/100)
- `examples/lock-before.json`, `examples/lock-after.json` — diff demo (REVIEW, 68/100)

## Tests

```text
cd tools && python3 -m unittest discover -s tests -t . -v
```

335 tests: rules, parsers, scoring, CLI exit codes, docs consistency (catalogue ↔ skill
reference, manifests, icons, bundle hygiene, forbidden imports).
