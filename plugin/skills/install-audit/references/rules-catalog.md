# Install Guard rule catalogue (48 rules)

Source of truth: `tools/ig/catalog.py`. Every finding in a report names one of these rule IDs.
Severity fixes the score weight (`references/scoring.md`). **One finding per rule per file** —
list every match for that rule in the evidence list.

## Summary table

| Rule | Severity | Title |
| --- | --- | --- |
| NM-101 | medium | Install-time lifecycle script declared |
| NM-102 | critical | Install script fetches or executes remote code |
| NM-103 | critical | Install script touches credential material |
| NM-104 | medium | Git or URL dependency specifier |
| NM-105 | low | Local path dependency |
| NM-106 | low | Wildcard or latest version range |
| NM-107 | high | Typosquat dependency name |
| NM-108 | medium | Near-miss or combosquat dependency name |
| NM-109 | medium | npm: alias dependency pointing at a different package |
| NM-110 | low | Long encoded blob in a script |
| NM-111 | medium | publishConfig.registry is not the public npm registry |
| NM-112 | medium | overrides/resolutions redirects a package to git, URL or a local path |
| NC-201 | critical | Literal auth token or password in .npmrc |
| NC-202 | high | registry points to a non-npmjs host |
| NC-203 | medium | Scoped registry points to a non-npmjs host |
| NC-204 | low | strict-ssl=false |
| NC-205 | high | onload-script set in .npmrc |
| NC-206 | high | Registry URL uses cleartext http:// |
| NC-207 | medium | always-auth=true toward a third-party host |
| NC-208 | low | audit=false |
| NC-209 | info | .npmrc does not set ignore-scripts=true |
| LK-301 | high | Locked package resolves from a non-npmjs host |
| LK-302 | high | Locked package resolves over http:// |
| LK-303 | medium | Registry package missing integrity hash |
| LK-304 | low | Locked packages declare install scripts |
| LK-305 | medium | Lockfile resolves a package from a local path outside the project |
| LK-306 | medium | Lockfile resolves a package from git or ssh |
| LK-307 | medium | Dependencies declared but no lockfile committed |
| LK-308 | high | Locked package name is a typosquat |
| LK-309 | low | Legacy sha1 integrity hash |
| LK-310 | medium | Manifest dependency missing from lockfile |
| PY-401 | high | extra-index-url set (dependency confusion) |
| PY-402 | high | index-url points to a non-PyPI host |
| PY-403 | medium | Git, URL or out-of-tree requirement |
| PY-404 | low | Unpinned requirement |
| PY-405 | high | Typosquat PyPI package name |
| PY-406 | medium | Near-miss or combosquat PyPI package name |
| PY-407 | high | setup.py runs code at build time |
| PY-408 | medium | trusted-host set |
| PY-409 | medium | find-links points to a URL |
| HY-501 | low | CI action pinned to a tag, not a commit SHA |
| HY-502 | medium | CI action pinned to a mutable branch |
| HY-503 | high | Privileged CI trigger checks out untrusted PR code |
| HY-504 | medium | CI grants permissions: write-all |
| HY-505 | medium | CI downloads and executes a remote script |
| HY-506 | low | CI runs npm install instead of npm ci |
| HY-507 | low | engines.npm missing or below 12 |
| HY-508 | info | No project .npmrc with ignore-scripts=true |

## NM — npm manifest (package.json)

### NM-101 — Install-time lifecycle script declared
- **Severity:** medium
- **Detects:** package.json `scripts` has one of `preinstall`, `install`, `postinstall`, `prepare`. Those run automatically on `npm install` (and `prepare` also runs for git/local dependencies).
- **Fix:** Install with `npm install --ignore-scripts`, read each lifecycle script, and allow it only after you have reviewed it.

### NM-102 — Install script fetches or executes remote code
- **Severity:** critical
- **Detects:** A lifecycle script value (preinstall/install/postinstall/prepare) matches any of: `curl`, `wget`, `powershell`, `Invoke-WebRequest`, `iwr`, `| sh`, `| bash`, `| zsh`, `sh -c`, `bash -c`, `node -e`, `node --eval`, `eval(`, `new Function(`, `base64 -d`, `base64 --decode`, `atob(`, or any `http://`/`https://` URL.
- **Fix:** Remove the lifecycle script or pin and review the package version; never install with lifecycle scripts enabled while this matches.

### NM-103 — Install script touches credential material
- **Severity:** critical
- **Detects:** A lifecycle script value references `.npmrc`, `_authToken`, `.ssh`, `id_rsa`, `.aws`, `.kube`, `.docker/config`, `login.keychain`, `GITHUB_TOKEN`, `NPM_TOKEN`, or `AWS_SECRET_ACCESS_KEY`.
- **Fix:** Treat this as an infostealer pattern: remove the script, rotate every credential the process could read, and do not install this package.

### NM-104 — Git or URL dependency specifier
- **Severity:** medium
- **Detects:** A value in `dependencies`, `devDependencies` or `optionalDependencies` starts with `git+`, `git://`, `ssh://`, `github:`, `gitlab:`, `bitbucket:`, `http://` or `https://`.
- **Fix:** Prefer a registry version pinned by a lockfile with an integrity hash; if a git URL is required, pin a full commit SHA.

### NM-105 — Local path dependency
- **Severity:** low
- **Detects:** A dependency value starts with `file:` or `link:` (a tarball, folder or symlink on disk rather than the registry).
- **Fix:** Check where the path points; do not install a path that leaves the repository.

### NM-106 — Wildcard or latest version range
- **Severity:** low
- **Detects:** A dependency value is `*`, `latest`, `x`, `X`, an empty string, or a range that allows any version such as `>=0.0.0`.
- **Fix:** Pin a concrete range so the next install cannot silently pull a different package.

### NM-107 — Typosquat dependency name
- **Severity:** high
- **Detects:** A dependency name (after stripping an `@scope/` prefix) is either a one-character edit (insert, delete, substitute or adjacent swap — Damerau-Levenshtein distance 1, name length ≥ 4) of a top npm package name, or (PyPI only) a separator variant of one (`python_dateutil` vs `python-dateutil`). Exact matches to a top name, including an `@scope/<top-name>` form, are not hits.
- **Fix:** Check the spelling against the official package name; if it is not the package you meant, remove it before installing.

### NM-108 — Near-miss or combosquat dependency name
- **Severity:** medium
- **Detects:** A dependency name is two edits from a top npm package (name length ≥ 10), or is `<top-package><suffix>` for one of the listed suffixes (`-utils`, `-tools`, `-helper`, `-helpers`, `-sdk`, `-cli`, `-api`, `-js`, `-node`, `-client`, `-server`, `-plus`, `-pro`, `-python`, `-py`, `-official`) and is not itself in the top list.
- **Fix:** Confirm the package on its registry page (owner, downloads, repository). Legitimate companion packages exist; do not install an unknown owner's variant.

### NM-109 — npm: alias dependency pointing at a different package
- **Severity:** medium
- **Detects:** A dependency value starts with `npm:` and the alias target name (before `@version`) differs from the dependency key.
- **Fix:** Check what the alias really installs; aliases hide the real package name from a quick read of package.json.

### NM-110 — Long encoded blob in a script
- **Severity:** low
- **Detects:** A script in `scripts` contains a contiguous run of 120 or more base64 or hex characters (an obfuscated command).
- **Fix:** Decode and review the blob; do not run obfuscated install scripts.

### NM-111 — publishConfig.registry is not the public npm registry
- **Severity:** medium
- **Detects:** package.json `publishConfig.registry` points at a host other than `registry.npmjs.org`.
- **Fix:** Confirm the registry is intended; a modified publishConfig can redirect releases to an untrusted host.

### NM-112 — overrides/resolutions redirects a package to git, URL or a local path
- **Severity:** medium
- **Detects:** An entry in `overrides` or `resolutions` has a value starting with `git+`, `git://`, `ssh://`, `github:`, `gitlab:`, `bitbucket:`, `http://`, `https://`, `file:` or `link:`.
- **Fix:** Remove the redirect or pin a reviewed commit; overrides can silently replace a trusted dependency.

## NC — npm config (.npmrc)

### NC-201 — Literal auth token or password in .npmrc
- **Severity:** critical
- **Detects:** A line in `.npmrc` sets `_authToken`, `_auth`, `:_password` or `_password` to a literal value (not an env placeholder like `${NPM_TOKEN}`).
- **Fix:** Remove the token from the file and from git history, rotate it at the registry, and use an environment variable or a credential helper instead.

### NC-202 — registry points to a non-npmjs host
- **Severity:** high
- **Detects:** An unscoped `registry=` line in `.npmrc` uses a host other than `registry.npmjs.org`.
- **Fix:** Confirm the registry is a trusted private mirror; otherwise remove the line so packages resolve from the public registry.

### NC-203 — Scoped registry points to a non-npmjs host
- **Severity:** medium
- **Detects:** A line `@scope:registry=` in `.npmrc` uses a host other than `registry.npmjs.org`.
- **Fix:** Confirm the scoped registry is intended and trusted (a private scope needs one); an attacker-registered scope can serve packages under that scope.

### NC-204 — strict-ssl=false
- **Severity:** low
- **Detects:** `.npmrc` sets `strict-ssl=false`, disabling TLS certificate checks.
- **Fix:** Remove the line; fix the certificate instead of disabling verification.

### NC-205 — onload-script set in .npmrc
- **Severity:** high
- **Detects:** `.npmrc` sets `onload-script=`, which runs a script at npm startup.
- **Fix:** Remove it; review what the script does.

### NC-206 — Registry URL uses cleartext http://
- **Severity:** high
- **Detects:** A `registry=` or `@scope:registry=` value starts with `http://`.
- **Fix:** Use `https://`; cleartext registry traffic can be tampered with.

### NC-207 — always-auth=true toward a third-party host
- **Severity:** medium
- **Detects:** `.npmrc` sets `always-auth=true` while a non-npmjs registry host is configured.
- **Fix:** Send credentials only to the host that needs them with a host-scoped `//host/:_authToken` line instead.

### NC-208 — audit=false
- **Severity:** low
- **Detects:** `.npmrc` sets `audit=false`, turning off npm's install-time advisory check.
- **Fix:** Remove the line so advisory information is still shown at install time.

### NC-209 — .npmrc does not set ignore-scripts=true
- **Severity:** info
- **Detects:** A project `.npmrc` exists but has no `ignore-scripts=true` line.
- **Fix:** Add `ignore-scripts=true` and opt in per package (`npm install --ignore-scripts` or `npm rebuild <pkg>`) — see the safe install runbook.

## LK — lockfile

### LK-301 — Locked package resolves from a non-npmjs host
- **Severity:** high
- **Detects:** A lockfile entry's `resolved`/`tarball` URL has a host other than `registry.npmjs.org`.
- **Fix:** Remove the lockfile entry and reinstall from the public registry; confirm who controls that host.

### LK-302 — Locked package resolves over http://
- **Severity:** high
- **Detects:** A lockfile entry's `resolved`/`tarball` URL starts with `http://`.
- **Fix:** Re-resolve the package over https:// and regenerate the lockfile.

### LK-303 — Registry package missing integrity hash
- **Severity:** medium
- **Detects:** A package entry resolved from `registry.npmjs.org` has no `integrity` field.
- **Fix:** Regenerate the lockfile so npm records the integrity hash; do not install a package whose tarball cannot be verified.

### LK-304 — Locked packages declare install scripts
- **Severity:** low
- **Detects:** One or more lockfile entries have `hasInstallScript: true` (they run preinstall/install/postinstall code during `npm install`).
- **Fix:** Review the listed packages (and install with `--ignore-scripts`); allow install scripts only for packages you recognize.

### LK-305 — Lockfile resolves a package from a local path outside the project
- **Severity:** medium
- **Detects:** A lockfile entry's `resolved` starts with `file:` or a path and contains `..` or is an absolute path.
- **Fix:** Remove the out-of-tree dependency; do not let an install pull code from outside the repository.

### LK-306 — Lockfile resolves a package from git or ssh
- **Severity:** medium
- **Detects:** A lockfile entry's `resolved` starts with `git+`, `git://`, `ssh://`, `github:`, `gitlab:` or `bitbucket:`.
- **Fix:** Pin a full commit SHA if a git source is truly required, and review the repository.

### LK-307 — Dependencies declared but no lockfile committed
- **Severity:** medium
- **Detects:** package.json declares dependencies but the project root has no `package-lock.json`, `npm-shrinkwrap.json`, `pnpm-lock.yaml` or `yarn.lock`.
- **Fix:** Commit a lockfile so every install resolves the same verified tarballs.

### LK-308 — Locked package name is a typosquat
- **Severity:** high
- **Detects:** A package name inside the lockfile is a one-edit typo (or, on PyPI, a separator variant) of a top package name — same rule as NM-107.
- **Fix:** Find who added the dependency, remove it, and rotate any credential the install could reach.

### LK-309 — Legacy sha1 integrity hash
- **Severity:** low
- **Detects:** A lockfile entry's `integrity` starts with `sha1-`.
- **Fix:** Regenerate the lockfile so entries carry sha512 hashes.

### LK-310 — Manifest dependency missing from lockfile
- **Severity:** medium
- **Detects:** A name in package.json `dependencies`/`devDependencies`/`optionalDependencies` does not appear in the lockfile package list.
- **Fix:** Run the install with lifecycle scripts disabled, re-read the lockfile diff, then commit the regenerated lockfile.

## PY — Python

### PY-401 — extra-index-url set (dependency confusion)
- **Severity:** high
- **Detects:** A requirements file or pip config sets `--extra-index-url` / `extra-index-url`. pip searches every index, so a public package with the same name can win over the private one.
- **Fix:** Remove the extra index or scope the dependency to the intended index; prefer hashes (`--require-hashes`).

### PY-402 — index-url points to a non-PyPI host
- **Severity:** high
- **Detects:** `--index-url` / `-i` / `index-url` points to a host other than `pypi.org`, `files.pythonhosted.org` or `pypi.python.org`.
- **Fix:** Confirm the mirror is trusted; otherwise remove the override.

### PY-403 — Git, URL or out-of-tree requirement
- **Severity:** medium
- **Detects:** A requirement (requirements file or pyproject `[project].dependencies`) starts with `git+`, `hg+`, `svn+`, `bzr+`, `http://`, `https://`, `file://`, or an editable `-e` points outside the current directory.
- **Fix:** Prefer a pinned PyPI release with a hash; if a git URL is required, pin a full commit SHA.

### PY-404 — Unpinned requirement
- **Severity:** low
- **Detects:** A requirement has no `==`/`===` version pin and is not a URL or local path.
- **Fix:** Pin a version so the next install cannot silently pull a different release.

### PY-405 — Typosquat PyPI package name
- **Severity:** high
- **Detects:** A requirement name, after PEP 503 normalization (lowercase, `-`/`_`/`.` → `-`), is a one-edit typo of a top PyPI package or a separator variant of one.
- **Fix:** Check the spelling against the official package name; remove a misspelled requirement before installing.

### PY-406 — Near-miss or combosquat PyPI package name
- **Severity:** medium
- **Detects:** A requirement name is two edits from a top PyPI package (name length ≥ 10), or `<top-package><suffix>` for one of the listed suffixes and not itself in the top list.
- **Fix:** Confirm the package on pypi.org (owner, project links, release history) before installing.

### PY-407 — setup.py runs code at build time
- **Severity:** high
- **Detects:** setup.py imports or calls network/subprocess/exec primitives (`subprocess`, `os.system`, `os.popen`, `urllib`, `requests`, `socket`, `http.client`, `eval(`, `exec(`, `__import__`) or defines a custom `cmdclass`.
- **Fix:** Read setup.py in full before installing; install with `pip install --no-build-isolation` only after review, or use a wheel from a trusted source.

### PY-408 — trusted-host set
- **Severity:** medium
- **Detects:** `--trusted-host` / `trusted-host` is set in a requirements file or pip config, skipping TLS verification for that host.
- **Fix:** Remove it and fix the certificate chain instead.

### PY-409 — find-links points to a URL
- **Severity:** medium
- **Detects:** `-f` / `--find-links` / `find-links` points to an `http://` or `https://` URL, letting pip fetch wheels from an arbitrary page.
- **Fix:** Remove the URL find-links entry; install from the index with hashes.

## HY — install hygiene & CI

### HY-501 — CI action pinned to a tag, not a commit SHA
- **Severity:** low
- **Detects:** A GitHub Actions `uses:` line refers to a tag (`@v4`, `@v1.2.3`) rather than a full 40-character commit SHA.
- **Fix:** Pin the action to its full commit SHA (tags can be moved).

### HY-502 — CI action pinned to a mutable branch
- **Severity:** medium
- **Detects:** A GitHub Actions `uses:` line refers to `@main`, `@master`, `@HEAD`, `@latest`, `@develop`, or has no `@ref` at all.
- **Fix:** Pin the action to a full commit SHA.

### HY-503 — Privileged CI trigger checks out untrusted PR code
- **Severity:** high
- **Detects:** A workflow uses `pull_request_target` (or `workflow_run`) and also references the PR head (`pull_request.head`, `github.head_ref`) in a checkout ref/repository.
- **Fix:** Do not run install/build steps on PR head code under `pull_request_target`; remove the head checkout or the secrets from that workflow.

### HY-504 — CI grants permissions: write-all
- **Severity:** medium
- **Detects:** A workflow sets `permissions: write-all`.
- **Fix:** Declare the minimal permissions the job needs (e.g. `contents: read`).

### HY-505 — CI downloads and executes a remote script
- **Severity:** medium
- **Detects:** A workflow contains `curl ... | bash/sh/zsh` or `wget ... | sh` or `iwr ... | iex` / `Invoke-WebRequest ... | iex`.
- **Fix:** Download, verify a checksum, and run a pinned version instead of piping a remote script to a shell.

### HY-506 — CI runs npm install instead of npm ci
- **Severity:** low
- **Detects:** A workflow run step calls `npm install` / `npm i` without `--ignore-scripts` (instead of `npm ci`).
- **Fix:** Use `npm ci --ignore-scripts` so the lockfile is enforced and lifecycle scripts do not run.

### HY-507 — engines.npm missing or below 12
- **Severity:** low
- **Detects:** package.json has no `engines.npm` field, or it names a major version below 12. npm 12+ does not run `preinstall` hooks by default.
- **Fix:** Add `"engines": {"npm": ">=12"}` so installs use an npm that skips preinstall hooks.

### HY-508 — No project .npmrc with ignore-scripts=true
- **Severity:** info
- **Detects:** The scanned project root has no `.npmrc` file at all.
- **Fix:** Add a project `.npmrc` with `ignore-scripts=true` and opt in to install scripts per package (see the safe install runbook).

