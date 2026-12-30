# Safe install runbook (what to tell the user)

When the scan returns REVIEW or BLOCK, the user still needs to work. Recommend this order and
never run the commands yourself.

## npm

1. Read the findings and fix the BLOCK items first (remove the lifecycle script or the
   misspelled dependency, correct `.npmrc`).
2. Add a project `.npmrc` with `ignore-scripts=true` so install scripts do not run by default.
3. Install from the lockfile without scripts:

   ```
   npm ci --ignore-scripts
   ```

4. If a package genuinely needs its install script (esbuild, sharp, puppeteer, …), allow it
   one package at a time after reading its `scripts`:

   ```
   npm view <pkg> scripts repository.url maintainers time.modified
   npm rebuild <pkg>
   ```

5. After adding any dependency, diff the lockfile before committing:

   ```
   install-guard diff --before <old package-lock.json> --after package-lock.json
   ```

6. Use npm 12 or newer (`engines.npm >= 12`): it skips `preinstall` hooks by default.
7. In CI use `npm ci --ignore-scripts` and pin every `uses:` action to a full commit SHA.

## Python

1. Remove `--extra-index-url`, `--trusted-host`, URL `--find-links` and non-PyPI index hosts
   unless the user confirms the mirror is theirs.
2. Install with hashes where possible (`pip install --require-hashes -r requirements.txt`).
3. For a package you do not recognize, download without building first and read `setup.py` /
   build hooks:

   ```
   pip download --no-deps --no-binary :all: <pkg> -d ./review
   ```

4. Prefer `==` pins; a git requirement must carry a full commit SHA.

## When to stop

- Any critical finding (NM-102, NM-103, NC-201) — do not install until the line is removed
  and, if a token was exposed, the token is rotated at the registry.
- If a suspicious install may already have run (someone installed before this scan), follow
  the incident checklist in `skills/lockfile-diff/references/incident-triage.md`.
