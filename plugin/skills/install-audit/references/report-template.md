# Install Safety Report template

Write the report as Markdown in this exact shape (fill in the bracketed parts):

```markdown
# Install Safety Report

- **Verdict:** REVIEW — review the findings before running an install
- **Install Safety Score:** 62/100
- **Scanned at:** 2026-12-30 15:30 (KST, +0900)
- **Path:** `[path the user gave]`
- **Method:** static offline review of dependency files (no network, no code executed)

## Summary

| Severity | Count |
| --- | --- |
| Critical | 0 |
| High | 1 |
| Medium | 2 |
| Low | 1 |
| Info | 0 |
| Findings total | 4 |
| Files read | 3 |

**Verdict reason:** REVIEW: 1 high, 2 medium, 1 low; score 62/100.

## Findings

| # | Rule | Severity | File | Finding |
| --- | --- | --- | --- | --- |
| 1 | NM-102 | critical | `package.json` | 1 lifecycle script(s) fetch or execute remote code (curl, pipe to shell) |

### 1. NM-102 — Install script fetches or executes remote code
- **Severity:** critical
- **File:** `package.json`
- **Finding:** 1 lifecycle script(s) fetch or execute remote code (curl, pipe to shell)
- **Evidence:**
  - `scripts.postinstall: curl -fsSL https://example.com/install.sh | sh`
- **Fix:** Remove the lifecycle script or pin and review the package version; never install with lifecycle scripts enabled while this matches.

## Files read

`package.json`, `.npmrc`

## Next steps

1. **[critical] NM-102** — Remove the lifecycle script …
2. After changes, re-run the scan and confirm the score/verdict.

## Limits

- Static, offline review only: nothing was downloaded, installed or executed, and no
  registry, advisory feed or online malware database was queried.
- Name checks compare against a bundled list of popular packages (2026-12) — a CLEAR result
  is not a proof of safety.
- Lockfile entries are checked as written; a stale lockfile can hide the version an install
  would actually resolve.
- Files over 256 KiB, symlinks, binary files, node_modules and virtualenvs are skipped.
```

Rules for filling it:

- Verdict wording after the dash: `BLOCK — fix the critical/high findings before running an
  install`, `REVIEW — review the findings before running an install`, `CLEAR — no static red
  flags found (not a proof of safety)`.
- "Verdict reason" is exactly `<VERDICT>: <counts>; score <score>/100.` where counts are the
  non-zero severities in the order critical, high, medium, low (e.g. `2 high, 8 medium, 6 low`),
  or `no findings above info` when there are none.
- Every finding appears in the findings table (with `|` replaced by `/` in its message) and as
  its own detail block, in the same order.
- "Next steps" lists up to 8 unique rules (skip `info`), worst first, in the form
  `N. **[severity] RULE-ID** — <fix>`, followed by "After changes, re-run the scan and confirm
  the score/verdict." If there are no findings above info, write the single line: "No static
  red flags to fix. Still install with lifecycle scripts disabled (`npm ci --ignore-scripts`,
  `pip install --require-hashes`) and review any new lockfile entry."
- If there are notes (unreadable/unparsable files), add a `## Notes` section before Limits.
- If there are no findings at all, the Findings section reads `No findings.`
