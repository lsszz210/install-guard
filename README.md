# Install Guard

**Audit a repository's dependency install surface before you run `npm install` or `pip install`.**

Install Guard is a free, offline, Markdown-only plugin for Claude Code, Antigravity, Gemini CLI
and Codex. It reads your dependency files, applies 48 deterministic supply-chain rules, and
returns rule IDs, an **Install Safety Score** out of 100 and one verdict: **CLEAR**, **REVIEW**
or **BLOCK** — plus a `package-check` name check and a `lockfile-diff` for what an install
added. Nothing is downloaded, installed, executed or uploaded.

> CLEAR means "no static red flags found" — it is not a proof of safety.

The plugin bundle lives in [`plugin/`](plugin/README.md) (the folder submitted to the Claude
directory). The repository root also holds a stdlib-only Python CLI (`tools/`), examples and
tests.

## Why (2026 context)

- Shai-Hulud / ChainDrop (August 2026): 1,557 poisoned npm versions across 435 packages in
  about two hours; 2,225 component versions counted in total.
- December 2026 dependency-confusion waves on Dec 3, 4, 17, 24 and 28 — postinstall beacons
  under internal-looking names, and a scaffolding CLI that read `~/.npmrc` and sent the npm
  token to a third-party endpoint.
- PyPI: ~1,800 malicious publications in Q1 2026; 1,148 typosquats flagged Jan–Jun 2026.
- npm 12+ no longer runs `preinstall` hooks by default — a free mitigation most repos have
  not turned on.

See [`MARKET_RESEARCH.md`](MARKET_RESEARCH.md) for sources and the competitor scan.

## What the plugin checks

48 rules in five families (full table: `plugin/skills/install-audit/references/rules-catalog.md`):

| Family | Rules | Examples |
| --- | --- | --- |
| NM — package.json | 12 | preinstall/install/postinstall/prepare scripts; curl/wget/pipe-to-shell/node -e; `.npmrc`/`.ssh`/token references; git/URL/local deps; wildcard versions; typosquat & combosquat names; `npm:` aliases; long base64 blobs; publishConfig; overrides |
| NC — .npmrc | 9 | literal `_authToken`/`_auth`/`_password` (masked), non-npmjs or http registry, scoped registry, strict-ssl, onload-script, always-auth, audit=false, missing ignore-scripts |
| LK — lockfile | 10 | off-registry resolved URLs, http, missing integrity, `hasInstallScript`, out-of-tree paths, git sources, typosquat names, sha1 integrity, stale lockfile |
| PY — Python | 9 | `--extra-index-url`, non-PyPI index, trusted-host, URL find-links, git/URL requirements, unpinned pins, typosquat names, setup.py build-time code |
| HY — hygiene & CI | 8 | action pinned to tag/branch, `pull_request_target` + PR head checkout, write-all, curl-pipe-shell, npm install vs npm ci, engines.npm < 12, missing .npmrc |

Skills: `install-audit`, `package-check`, `lockfile-diff`. Agent: `install-reviewer` (read-only).

## Install

```text
claude plugin marketplace add lsszz210/install-guard
claude plugin install install-guard@human-api-lab
```

Antigravity / Gemini CLI:

```text
agy plugin install https://github.com/lsszz210/install-guard
gemini extensions install https://github.com/lsszz210/install-guard
```

Codex / GPT-host compatibility: `plugin/.codex-plugin/plugin.json` declares the same
`skills/` folder; copy `plugin/skills/` into your Codex skills directory if your host does not
read `.codex-plugin` manifests.

## Optional CLI (`tools/`, Python 3.11+, stdlib only)

```text
python3 tools/install_guard.py scan --path .                        # text preview
python3 tools/install_guard.py scan --path . --format md --out "Install Safety Report.md"
python3 tools/install_guard.py scan --path . --format json --fail-on high
python3 tools/install_guard.py namecheck --name lodahs [--ecosystem npm|pypi]
python3 tools/install_guard.py diff --before old-lock.json --after package-lock.json
python3 tools/install_guard.py rules
```

Exit codes: 0 ok · 1 finding at or above `--fail-on` (default `high`) · 2 usage/input error.
Tests: `cd tools && python3 -m unittest discover -s tests -t .` (335 tests).

## Repository layout

```text
plugin/                      Claude directory submission root (Markdown/JSON/PNG only)
  .claude-plugin/plugin.json + icon.png
  .antigravity-plugin/plugin.json · .codex-plugin/plugin.json · gemini-extension.json
  skills/install-audit · skills/package-check · skills/lockfile-diff
  agents/install-reviewer.md · rules/GEMINI.md
tools/                       stdlib Python CLI (ig/ package) + examples + tests
MARKET_RESEARCH.md · QA report in work/plugins/install-guard-qa/
```

## Scoring

100 − (critical 30 · high 15 · medium 7 · low 2 · info 0), clamped at 0.
BLOCK = any critical or score < 60 · REVIEW = any high/medium or score < 90 · CLEAR = otherwise.

## Privacy and security

No network, no telemetry, no account. Tools: Read, Grep, Glob, LS. Credential values are masked
as `****`. See `plugin/PRIVACY.md`, `plugin/SECURITY.md`.

## Licence

MIT · © 2026 Sangseon Lee / Human API Lab
