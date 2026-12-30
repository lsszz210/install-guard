# Privacy

Install Guard is a local, Markdown-only plugin. It runs inside your Claude Code,
Antigravity, Gemini CLI or Codex session and only reads the files you point it at.

- **No network.** It makes no HTTP requests and contacts no server.
- **No account, no telemetry.** It has no sign-in, no analytics, and no usage reporting.
- **No remote storage.** Nothing is uploaded. The report (`Install Safety Report.md`, or the
  path you pass with `--out`) is written to your own disk and stays there until you delete it.
- **What it reads.** Dependency files under the folder you name (default: the current
  project): `package.json`, `.npmrc`, `package-lock.json` / `npm-shrinkwrap.json` /
  `pnpm-lock.yaml` / `yarn.lock`, `requirements*.txt`, `pyproject.toml`, `setup.py`,
  `pip.conf`, `pip.ini` and `.github/workflows/*.yml`. It skips `.git`, `node_modules`,
  virtualenvs, build folders, binaries, symlinks and files over 256 KiB.
- **What it shows.** Evidence is file name, line number and a one-line excerpt clipped to 96
  characters. Credential-looking values (`.npmrc` `_authToken` / `_auth` / `_password` /
  `token=` assignments) are replaced with `****` before a match is stored or displayed. The
  optional Python CLI does the same.
- **Personal data.** The plugin does not collect or store personal data. A report may quote a
  line from your own project file; that stays in your local file.
- **Not for people under 18.**

Questions: open an issue at https://github.com/lsszz210/install-guard/issues.
