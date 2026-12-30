# Suspicious install already ran? Incident triage checklist

If a package with an install script, a typosquat name, or an off-registry tarball may already
have been installed, treat the machine as exposed and walk through this list in order. This
is a general checklist based on the 2026 npm worm / dependency-confusion advisories cited in
MARKET_RESEARCH.md — not a malware scanner.

1. **Stop and isolate.** Do not run `npm install` again or start the project. Disconnect the
   machine from untrusted networks if a critical finding (NM-102, NM-103, NC-201) matched.
2. **Find what was added.** Diff the lockfile against the last committed version and list
   every added package with `hasInstallScript: true` or an unusual `resolved` host.
3. **Check the files the install could touch.**
   - `~/.npmrc` and the project `.npmrc` for `_authToken` values
   - `~/.ssh/`, `~/.aws/credentials`, `~/.kube/config`, `~/.docker/config.json`
   - `.claude/settings.json` hook entries, `.vscode/tasks.json` with `runOn: folderOpen`,
     and any new `setup.mjs` / `math_init.js` files in `node_modules`
   - `git status` and recent commits/branches in connected repositories
4. **Rotate, then remove.**
   - Rotate npm tokens (start with any token that has publish rights or `bypass_2fa`),
     GitHub PATs / Actions tokens, cloud keys, SSH keys, CI secrets.
   - Remove the package and `node_modules`, clear the npm cache, reinstall with
     `npm ci --ignore-scripts`.
5. **Rebuild valuable runners.** CI runners and build machines are the highest-value targets:
   rebuild them from a clean image instead of cleaning in place.
6. **Report.** Tell the registry (npm support / security) and the maintainer of any package
   whose name was impersonated; keep the lockfile diff and file timestamps as evidence.
7. **Prevent repeat.** Add a project `.npmrc` with `ignore-scripts=true`, use npm 12+,
   pin CI actions to commit SHAs, and re-run `install-audit` (it must be CLEAR before the next
   install).
