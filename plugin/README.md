# Install Guard

**Audit a repository's dependency install surface before you run `npm install` or `pip install`.**

In 2026 the npm ecosystem was hit by the Shai-Hulud / ChainDrop worm (2,225 compromised
package versions in August 2026) and by repeated dependency-confusion waves — December 2026
alone saw postinstall beacons registered under internal-looking `mtsso-*`, `oa-skill` and
`@apmixbot/*` names, and a scaffolding CLI that read `~/.npmrc` and sent the installer's npm
token to a third-party endpoint. Malicious code runs at **install time**, before anyone
imports the package.

Install Guard is a free, offline, Markdown-only plugin for Claude Code (also loadable in
Antigravity, Gemini CLI and Codex). It reads your dependency files, applies 48 deterministic
rules, and returns rule IDs, an **Install Safety Score** out of 100 and one verdict:
**CLEAR**, **REVIEW** or **BLOCK**.

It contains no scripts, hooks, MCP servers, binaries or telemetry. Everything runs inside
your session against local files only; nothing is uploaded or sent anywhere. Its tools are
limited to Read, Grep, Glob and LS.

> CLEAR means "no static red flags found" — it is not a proof of safety.

## What it checks

Three skills, 48 deterministic rules:

| Skill | Rules | What it finds |
| --- | --- | --- |
| `install-audit` | 48 (NM, NC, LK, PY, HY) | **NM** package.json lifecycle scripts (preinstall/install/postinstall/prepare), remote-code and credential patterns, git/URL/local specs, wildcard versions, typosquat and combosquat names, `npm:` aliases, long encoded blobs, publishConfig, overrides · **NC** `.npmrc` literal tokens (masked), non-npmjs or http registries, scoped registries, strict-ssl, onload-script, always-auth, audit · **LK** lockfile resolved hosts, http, missing integrity, `hasInstallScript`, out-of-tree paths, git sources, typosquat names, sha1 integrity, stale lockfile · **PY** extra-index-url, non-PyPI index, trusted-host, find-links URL, git/URL requirements, unpinned pins, typosquat names, setup.py build-time code · **HY** CI action pinning, privileged triggers, write-all, curl-pipe-shell, npm install vs npm ci, engines.npm, missing .npmrc |
| `package-check` | NM-107/108, PY-405/406 | Is this package name a misspelling of a top npm or PyPI package? Offline distance analysis + a safe install recipe. |
| `lockfile-diff` | LK-301…309 on added entries | What did this install add? New packages, install-script packages, off-registry entries, typosquat names — plus an incident checklist. |

One read-only agent, `install-reviewer`, re-checks findings and signs off the verdict. An
optional Python CLI (stdlib only, in `tools/` outside this plugin folder) runs the same rules
deterministically: `scan`, `namecheck`, `diff`, `rules`.

## Install

Claude Code, from this marketplace:

```text
claude plugin marketplace add lsszz210/install-guard
claude plugin install install-guard@human-api-lab
```

Or load a local checkout for one session:

```text
claude --plugin-dir ./plugin
```

Antigravity / Gemini CLI:

```text
agy plugin install https://github.com/lsszz210/install-guard
gemini extensions install https://github.com/lsszz210/install-guard
```

## Use

```text
/install-guard:install-audit --path .
/install-guard:package-check lodahs --ecosystem npm
/install-guard:lockfile-diff --before before-lock.json --after package-lock.json
```

Or just ask: "이 프로젝트 npm install 안전한지 점검해줘", "이 패키지 이름 typosquat 아닌지 확인해줘",
"npm install 후 뭐가 새로 들어왔는지 알려줘".

The audit writes `Install Safety Report.md` with the verdict, score, findings table, per-finding
detail (evidence + fix), files read, next steps and limits.

## Scoring

Start at 100; subtract critical 30, high 15, medium 7, low 2 (info 0).
BLOCK = any critical or score < 60 · REVIEW = any high/medium or score < 90 · CLEAR = otherwise.

## Limits

- Static review of the files you point it at: nothing is downloaded, installed or executed,
  and no registry, advisory feed or malware database is queried.
- Name checks compare against bundled top-package lists (snapshot 2026-12) — a CLEAR name is
  not a safe package.
- Files over 256 KiB, symlinks, binaries, `node_modules` and virtualenvs are skipped.

## Privacy and security

- No network, no telemetry, no account. Tools: Read, Grep, Glob, LS.
- Never echoes a credential: masked excerpts only.
- See `PRIVACY.md` and `SECURITY.md`.

## Licence

MIT · © 2026 Sangseon Lee / Human API Lab
