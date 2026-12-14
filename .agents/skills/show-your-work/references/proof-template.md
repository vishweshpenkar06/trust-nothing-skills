# Proof template (copy into every final summary)

```markdown
## Summary
<one or two sentences: what changed, in plain words>

## Claim table
| Requirement (verbatim) | Status | Evidence |
|---|---|---|
| <req 1> | DONE | `$ pytest tests/test_x.py -q` → `3 passed` (pasted below) |
| <req 2> | PARTIAL | `src/api.py:42` handles A; B not yet — see Not checked |
| <req 3> | UNVERIFIED | implemented in `src/ui.ts`; verify: `npm run dev` + open /settings |

## Evidence (pasted, not paraphrased)
$ <exact command>
<output verbatim, failures included>

## Files changed
- <path> — <what changed, one line>

## Not checked
- <honest gaps: suites not run, browsers/devices untested, edge cases skipped>
```

## Status definitions (use exactly these words)

- **DONE** — evidence at ladder rung 1–3 attached (command output /
  diff / file:line from disk).
- **PARTIAL** — named requirements done, named requirements not.
  "Mostly done" = PARTIAL + the missing list.
- **UNVERIFIED** — implemented, not checked. Must include *why* and the
  exact verification step for the user (one command preferred).
- **BLOCKED** — cannot proceed; blocker + what unblocks it.

## The two sentences that must always be findable

1. The command(s) you ran, verbatim, with output — a reader can re-run
   them today and get the same judgment.
2. `Not checked:` followed by at least one honest item. If you truly
   checked everything reachable, write what was out of reach
   (other OSes, browsers, load, production data) — there is always
   something.

## Numbers rule

Every count in prose must match the pasted output it cites. If paste
says `1 failed, 46 passed`, the table says exactly that — for the
failed one, PARTIAL/UNVERIFIED with a reason. Composed numbers are
the most common form of fake-done.
