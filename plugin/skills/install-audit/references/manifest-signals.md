# Worked examples — what matches and what does not

Use these examples to apply the catalogue the same way every time.

## package.json (NM)

**Lifecycle scripts.** Only `preinstall`, `install`, `postinstall` and `prepare` under
`scripts` count. `start`, `build`, `test`, `deploy` etc. do not (NM-101 does not fire; NM-102 /
NM-103 / NM-110 only look inside lifecycle scripts).

| `scripts` entry | Findings |
| --- | --- |
| `"postinstall": "node scripts/setup.js"` | NM-101 only (no fetch/credential token) |
| `"postinstall": "curl -fsSL https://cdn.example.com/setup.sh \| sh"` | NM-101 + NM-102 (curl, pipe to shell, URL) |
| `"install": "node -e \"fs.readFileSync(process.env.HOME + '/.npmrc')\""` | NM-101 + NM-102 (node -e) + NM-103 (.npmrc) |
| `"preinstall": "wget https://x.example/a -O -"` | NM-101 + NM-102 (wget, URL) |
| `"prepare": "husky install"` | NM-101 only |
| `"postinstall": "echo aGVsbG8= \| base64 -d \| sh"` | NM-101 + NM-102 (base64 -d, pipe to shell) |

NM-102 labels (use these words in the message): curl, wget, powershell, Invoke-WebRequest,
iwr, pipe to shell, sh -c, bash -c, node -e, eval(, new Function(, base64 -d, atob(, URL.

NM-103 labels: .npmrc, _authToken, .ssh, id_rsa, .aws, .kube, .docker/config, login.keychain,
GITHUB_TOKEN, NPM_TOKEN, AWS_SECRET_ACCESS_KEY.

**Dependency specifiers.**

| Dependency value | Finding |
| --- | --- |
| `git+https://github.com/example/x.git` | NM-104 medium |
| `github:example/x` | NM-104 medium |
| `https://example.com/x.tgz` | NM-104 medium |
| `file:../shared/x` or `link:../shared/x` | NM-105 low |
| `*`, `latest`, `x`, `""`, `>=0.0.0` | NM-106 low |
| `^4.17.21`, `~1.2.3`, `1.2.3` | none |
| `npm:typescript@^5.3.0` under key `my-cli` | NM-109 medium (target differs from key) |
| `npm:lodash@^4.17.21` under key `lodash` | none (same package) |

**Overrides / resolutions.** Any string value in `overrides` (including nested objects, key
path like `foo.bar`) or `resolutions` that starts with `git+`, `git://`, `ssh://`, `github:`,
`gitlab:`, `bitbucket:`, `http://`, `https://`, `file:` or `link:` → NM-112 medium.

**publishConfig.** `publishConfig.registry` with a host other than `registry.npmjs.org` →
NM-111 medium.

**Long blob.** Any script value containing 120+ contiguous base64 characters
(`A–Z a–z 0–9 + / =`) or hex characters → NM-110 low (not limited to lifecycle scripts).

## .npmrc (NC)

```
registry=https://npm.example.com/                 → NC-202 high
@myorg:registry=https://registry.example.com/     → NC-203 medium
//registry.npmjs.org/:_authToken=${NPM_TOKEN}     → none (env placeholder)
//registry.npmjs.org/:_authToken=<literal value>    → NC-201 critical (mask the value)
registry=http://npm.example.com/                  → NC-202 high + NC-206 high
strict-ssl=false                                  → NC-204 low
onload-script=./evil.js                           → NC-205 high
always-auth=true (with a third-party host above)  → NC-207 medium
audit=false                                       → NC-208 low
ignore-scripts=true                               → no NC-209
(an .npmrc without ignore-scripts=true)           → NC-209 info
```

Lines starting with `#` or `;` are comments. An `.npmrc` with only `ignore-scripts=true` is
clean.

## Lockfile (LK)

For each entry in `package-lock.json` `packages` (skip the `""` root and `"link": true`):

| Entry field | Finding |
| --- | --- |
| `resolved` host other than `registry.npmjs.org` | LK-301 high |
| `resolved` starting `http://` | LK-302 high |
| `resolved` on registry.npmjs.org with no `integrity` | LK-303 medium |
| `hasInstallScript: true` | LK-304 low (list names) |
| `resolved` starting `file:` with `..`, `file:/`, or an absolute path | LK-305 medium |
| `resolved` starting `git+`, `git://`, `ssh://`, `github:`, `gitlab:`, `bitbucket:` | LK-306 medium |
| package name is a one-edit typo / separator variant of a top package | LK-308 high |
| `integrity` starting `sha1-` | LK-309 low |

A resolved URL is `https://registry.npmjs.org/<name>/-/<file>.tgz` with a `sha512-…`
integrity → clean. For `pnpm-lock.yaml` read `tarball:` URLs and `integrity:` values; for
`yarn.lock` read `resolved` and `integrity` lines under each entry.

## Python (PY)

| Line | Finding |
| --- | --- |
| `--extra-index-url https://pypi.example.com/simple` | PY-401 high |
| `--index-url https://pypi.org/simple` | none |
| `--index-url https://mirror.example.com/simple` or `-i …` | PY-402 high |
| `--trusted-host pypi.example.com` | PY-408 medium |
| `--find-links https://example.com/wheels` or `-f …` | PY-409 medium |
| `git+https://github.com/example/helper.git@main` | PY-403 medium |
| `-e .` | none (current directory) |
| `-e ../other` | PY-403 medium |
| `numpy>=1.26` (no `==`) | PY-404 low |
| `requests==2.32.3` | none |
| `requests[socks]==2.32.3 ; python_version >= "3.9"` | none |
| `reqeusts==2.31.0` | PY-405 high (typo of requests; pinned, so no PY-404) |
| `python_dateutil==2.9.0` | PY-405 high (separator variant of python-dateutil) |
| `requests-utils==1.0.0` | PY-406 medium (combosquat) |

`pip.conf` / `pip.ini` keys: `extra-index-url` → PY-401, `index-url` non-PyPI → PY-402,
`trusted-host` → PY-408, `find-links` URL → PY-409.

`setup.py` → PY-407 high when the file uses any build-time primitive: `import subprocess` /
`subprocess.`, `os.system(`, `os.popen(`, `import urllib` / `urllib.`, `import requests` /
`requests.get(`, `import socket` / `socket.socket`, `http.client`, `eval(`, `exec(`,
`__import__`, `cmdclass`. A plain `install_requires=["requests==2.32.3"]` does **not** match.

## Workflows (HY)

| Workflow content | Finding |
| --- | --- |
| `uses: actions/checkout@v4` (tag) | HY-501 low |
| `uses: actions/checkout@main` (or `@latest`, `@HEAD`, no `@ref`) | HY-502 medium |
| `uses: actions/checkout@<40-hex-sha>`, `./local`, `docker://…` | none |
| `pull_request_target` (or `workflow_run`) together with `pull_request.head` or `github.head_ref` | HY-503 high |
| `permissions: write-all` | HY-504 medium |
| `curl … \| bash`, `wget … \| sh`, `iwr … \| iex` | HY-505 medium |
| `run: npm install` (not `npm ci`, not with `--ignore-scripts`, not `-g`) | HY-506 low |

`engines.npm` missing, or its first number below 12 → HY-507 low. No root `.npmrc` in a
project that has a `package.json` → HY-508 info.
