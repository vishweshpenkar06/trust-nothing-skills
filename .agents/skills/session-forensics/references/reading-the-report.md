# Reading the report — thresholds & actions

## Loops (consecutive identical commands ≥3)
- `sleep/wait/poll/check-status` repeats → polling without a wakeup
  signal. Fix in the skill/harness: bounded waiter with deadline.
- Same failing command retried unchanged ≥3 → agent isn't reading
  errors. Fix the brief (give it the error output up front) or stop
  conditions; don't just re-prompt harder.
- Legitimate exception: journald/log tail follow, build watchers —
  verify the command *should* repeat by design before calling it a bug.

## Repeated reads (same file ≥3, suspicious ≥5)
Context thrash signature. Causes: compaction forgetting the file,
agent not trusting its own notes, huge files re-read whole.
Fixes ranking: fresh session with excerpt in brief > targeted
grep/range reads > bigger context (last resort).

## Error clusters
- Front-loaded: discovery failures (wrong cwd, missing files, bad
  brief). Fix environment/brief, rerun cheap.
- Back-loaded + rising: session degeneration. Compact → handoff →
  fresh session. Late-session "done" claims get extra scrutiny
  (cross-check with show-your-work evidence).

## Tokens
- Recorded totals only; absence printed as such. Compare
  tokens-per-successful-task across sessions, never raw totals alone
  (a 10× token session that shipped beats a cheap loop).
- Cache-read tokens dominating = re-sending huge context repeatedly:
  see repeated reads.

## Claims vs trace
Count only. To verify a specific claim, grep the transcript around
the claim event for the alleged check's tool call *after* it.
Claim-then-check order is backwards proof.

## Privacy
Reports quote command strings. Redact paths/secrets before sharing
a report outside your machine.
