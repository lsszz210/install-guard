# Scoring and verdict rules

## Severity weights

| Severity | Weight |
| --- | --- |
| critical | 30 |
| high | 15 |
| medium | 7 |
| low | 2 |
| info | 0 |

`Install Safety Score = max(0, 100 − sum of weights of all findings)`.

## Verdict

| Verdict | Condition |
| --- | --- |
| `BLOCK` | at least one `critical` finding, **or** score < 60 |
| `REVIEW` | no `BLOCK` condition, and at least one `high` or `medium` finding, **or** score < 90 |
| `CLEAR` | otherwise (only `low` / `info` findings, score ≥ 90) |

`info` findings never change the verdict on their own (but many `low` findings can push the
score below 90 → `REVIEW`).

## Ordering

Findings are sorted worst first by severity (critical 4 → info 0), then by rule ID, then by
file path, then by message. The report's numbering follows this order.

## Aggregation

- **One finding per rule per file.** If one rule matches several lines/packages in the same
  file, emit a single finding: the message carries the count (e.g. "3 lifecycle script(s) …"),
  and the evidence lists every match (clip each to ~96 characters).
- Three rules are project-level and live on `package.json`: LK-307, LK-310 (cross-check with
  the root lockfile) and HY-507 (engines). HY-508 is reported with file `.npmrc`.

## Severity-to-fail-on gate (CLI companion)

`--fail-on` default is `high`: exit 1 when a finding at or above that severity exists.
`info` never triggers the gate.
