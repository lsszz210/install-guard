# Changelog

## 1.0.0 — 2026-12-30

- First release: Claude Code plugin + Antigravity plugin + Gemini CLI extension + Codex
  plugin manifest (`skills`).
- Skills: `install-audit`, `package-check`, `lockfile-diff` (+ 9 reference files).
- Agent: `install-reviewer` (read-only).
- Rules: 48 deterministic rules — NM 12, NC 9, LK 10, PY 9, HY 8.
- Install Safety Score (critical 30 · high 15 · medium 7 · low 2), verdicts CLEAR / REVIEW /
  BLOCK.
- Optional Python CLI (stdlib only): `scan`, `namecheck`, `diff`, `rules` (335 tests).
- Bundled top-package lists for npm and PyPI (snapshot 2026-12) for offline name checks.
