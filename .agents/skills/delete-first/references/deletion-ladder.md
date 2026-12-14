# The deletion ladder — worked examples

## Example 1: The date picker that didn't need to exist

Task: "Add a date picker to the form."

- Rung 2 check: no existing component.
- Rung 3 hits: `<input type="date">` — native, accessible, zero deps.
- Result: 1 line added, a planned library + wrapper + CSS deleted
  *from the plan* (never written). Net vs plan: −180 lines, −1 dep.

## Example 2: Bug fix that deletes

Task: "Users see stale totals after editing cart."

Diagnosis: totals cached in two places, one stale. Agent instinct:
add cache invalidation (new code, new bug surface).

Ladder: rung 5 — delete the cache entirely. Performance is fine at
this scale (measured: 0.4 ms total recompute). Diff: −64 lines,
cache module gone, stale bug impossible. Net-negative fix, tests
green untouched.

## Example 3: The wrapper that only forwards

Found during a fix: `formatTotal()` wraps `Intl.NumberFormat` with
one identical call site pattern ×14. Merge: call the formatter
directly (or one shared helper *if* formatting rules truly diverge —
they didn't). −38 lines, −1 concept.

## Example 4: When NOT to delete

Candidate "dead" export `legacyReport()` — grep shows no callers.
Before deleting: check templates (string names), CI (`grep -r
legacyReport .github`), docs, feature-flag configs. Found: nightly
job invoked by name from cron config outside the repo paths grepped.
Verdict: NOT dead. Reported as kept-with-evidence. Deletion without
the full search is gambling; the ladder requires proof.

## Measuring honestly

- Count with the detector, not vibes: `check_net_lines.py --mode …`
- Generated files and lockfiles skew counts — the detector lists
  per-file rows so reviewers can exclude them *visibly*, not silently.
- A refactor with net +5 and −300/+305 churn is not a shrink; report
  churn separately from net.
