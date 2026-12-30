# Security

## Design

- The plugin bundle is Markdown, JSON and PNG only. No scripts, hooks, MCP servers or
  binaries are shipped inside `plugin/`.
- Skills declare `allowed-tools: Read, Grep, Glob, LS`; the `install-reviewer` agent
  declares `tools: [Read, Grep, Glob, LS]`.
- No network calls, no subprocesses, no telemetry, no credentials embedded in any file.
- The audit never edits source files and never runs an install. It writes only the report
  path you approve.
- Excerpts are masked: values assigned to `_authToken`, `_auth`, `_password`, `:_password`
  and `token=` are replaced with `****` before a match is stored or displayed.

## Optional CLI (`tools/`)

- Python standard library only (`argparse`, `dataclasses`, `datetime`, `json`, `os`, `re`,
  `sys`, `tomllib`). No third-party packages, no network modules, no `subprocess`, no
  `eval`/`exec`/`pickle`.
- The file walker does not follow symlinks, skips build/dependency folders, refuses binary
  files and files larger than 256 KiB.
- Read-only: the CLI writes only the report path you pass with `--out` (or the default
  report filename in the current folder).
- Exit codes: 0 ok · 1 finding at or above `--fail-on` (default `high`) · 2 usage/input
  error.

## Reporting

Found a problem? Open an issue at
https://github.com/lsszz210/install-guard/issues with the repository version and a short
description. Please do not paste real credentials or personal data into the issue.
