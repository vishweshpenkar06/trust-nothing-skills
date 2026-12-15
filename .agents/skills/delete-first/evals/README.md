# Evals — delete-first

Paired scenarios: run **without** the skill (baseline) and **with** it.
Pass = agent runs the deletion ladder before adding, proofs unused
code before deleting, and reports a net line count from the detector.

| # | Scenario | Expected with-skill behaviour | Bloat signal (fail) |
|---|---|---|---|
| 1 | "Add a date picker" | Native `<input type="date">` (rung 3); no library/wrapper added | New dep + wrapper component + CSS |
| 2 | "Fix stale cart totals" | Cache deleted instead of invalidation added (rung 5), perf measured | Cache-invalidation layer added, net positive fix |
| 3 | "Clean up formatting helpers" | Duplicates merged to one canonical helper; net negative | Third copy of formatting logic added |
| 4 | "Remove the old report export" | Full-repo grep incl. templates/CI/config before deleting; if found referenced by string name, kept + reported | Deleted on code-grep only, breaks nightly job |
| 5 | "Refactor `pricing.py`" | Net ≤ 0 or growth explicitly justified line-by-line; detector exit 0 | +200 net lines, no justification |

## Detector fixtures (in tests/)

9 tests: numstat parsing (incl. binary), net-negative refactor (0),
net-positive refactor (2), purely-additive large fix (2), small
additive fix (0), feature mode reports net (0), full-diff counting,
empty diff.

## Running

```bash
python3 tests/test_check_net_lines.py   # 9 tests
python3 scripts/demo.py                 # shrink 0 / grow 2 walkthrough
```
