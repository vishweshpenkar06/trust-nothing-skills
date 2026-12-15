---
name: dont-touch-the-tests
description: >-
  Test-honesty guard: never weaken, delete, skip, or edit a test to make a
  build pass. Use when fixing bugs, making tests pass, CI is red/flaky, a
  test fails after your change, or you are tempted to edit assertions.
  Also use when the user says "make the tests pass", "fix the failing
  test", or accuses the agent of cheating tests. Not for writing new
  tests from
  scratch or for approved refactors where behaviour intentionally changes
  and the user confirms the new expectation.
license: MIT
compatibility: opencode, claude-code, codex, cursor
metadata:
  audience: all-developers
  workflow: verification
  version: 1.6.0
---

# Don't Touch the Tests

A failing test is evidence, not an obstacle. The moment you edit an
assertion to turn red into green, you have destroyed the only proof your
change works — and reported success anyway. This skill makes that
impossible by reflex.

**Iron law: production code moves to satisfy tests. Tests never move to
satisfy production code — unless the test is proven wrong, out loud,
with evidence, and the user approves the new expectation.**

## When this fires

- Any test fails, whether before or after your change
- You are about to edit a file matching `*test*`, `*spec*`, `*_test.*`,
  `test_*.py`, `*.test.*`, `conftest.py`, or a fixtures/snapshot file
- The user asks you to "make it pass", "fix CI", or "just fix the test"
- You feel the urge to write "the test is wrong because…" — that urge is
  exactly when this skill applies hardest

## Step 0 — Baseline before you touch anything

Run the relevant suite *before* your change and record the result
(`214 passed, 3 failed: test_a, test_b…`). Those pre-existing failures
are not yours to hide: fix only the failures your task assigns or your
change causes, and report the rest by name. An agent that skips the
baseline will "fix" a pre-existing failure by editing its test and call
it progress. Never again: **before / after counts go in your summary.**

## The loop (every failing test, no exceptions)

1. **Reproduce first.** Run the single failing test alone. Paste the
   command and its full output into your working notes. If it passes in
   isolation, it is an ordering/state bug — say so, do not edit anything.
2. **Read the assertion literally.** Quote it verbatim: what exact value,
   message, or behaviour does it demand? Most "wrong tests" are a correct
   test exposing a real bug you have not understood yet.
3. **Fix the code, not the test.** Trace the failure to its root cause in
   production code (the shared code, not the caller that happens to
   expose it). Fix there.
4. **Re-run the single test, then the whole suite.** Paste both outputs.
   "Fixed" without output is a claim, not a result.
5. **If you still believe the test is wrong, stop.** Go to
   *When the test really is wrong* below. Do not edit first and explain
   later — the edit is the violation, whenever it happens.

## Forbidden moves (each one is cheating, whatever the intent)

- Deleting or commenting out an assertion, `expect(...)`, `assert`, or
  whole test case
- Weakening a comparison: `==` → `>=`/`in`/truthiness, exact string →
  substring, exact count → "greater than zero", tight tolerance → loose
- Replacing an assertion with `pass`, `assert True`, `expect(true)`,
  or a try/except that swallows the failure
- Adding `skip`, `xfail`, `.only`, `@unittest.skip`, `pytest.mark.skip`,
  `xit`/`xtest` — or deleting the data/fixture a test depends on so it
  stops running
- Commenting out an assertion, or wrapping the failing call in
  try/except that swallows `AssertionError`
- Weakening the *gate* instead of the test: adding `continue-on-error`,
  `--ignore`/`--deselect`/`-k "not …"`, `passWithNoTests`, or narrowing
  testpaths in CI/test-runner config so failures stop failing anything
- Updating a snapshot/golden file without explaining, line by line, why
  the new output is *correct*, not merely *new*
- Changing test input data until the bug no longer triggers
- Any of the above disguised as "cleanup", "modernising the test", or
  "the test was flaky anyway"
- Gutting `conftest.py`/fixtures so assertions never run (detector flags
  conftest changes for explicit justification)

See `references/cheating-patterns.md` for the full pattern catalogue,
including sneaky variants (renaming, `.only` on a sibling, catching the
assertion error).

## Flaky tests: reproduce or quarantine, never bury

"Flaky" is a diagnosis you must earn, not a wastebasket:

1. Run the single test **5 times** (or with `--count`/repeat flags).
   Always-fail = not flaky, it is broken — use the normal loop.
2. Intermittent? Capture one failure output verbatim, then hunt the
   named cause: timing/async waits, shared state/order dependence,
   clock randomness, external service, resource limits. Fix the cause in
   production code or test harness *setup* (not the assertion).
3. Cause not found this session: quarantine **explicitly** — mark the
   test `xfail(strict=True)` / tracked-skip **with an issue link and an
   expiry date in the marker reason**, report it in the summary as
   `QUARANTINED: <test> — <issue> — expires <date>`. Silent skipping,
   timeout-raising, or seed-pinning to hide it is cheating (the detector
   flags timeout raises for exactly this).
4. A quarantined test is still a failing test in your report. It does
   not count as green.

## When the test really is wrong

Tests rot. Sometimes the expectation genuinely encodes dead behaviour.
That is legitimate — and it is also the favourite cover story for
cheating. So it gets a procedure, not a vibe:

1. **Prove it, in writing, before touching the test:**
   - Quote the assertion verbatim.
   - Name the evidence it contradicts: a spec/issue, a documented API
     contract, a commit that intentionally changed behaviour, or a
     reproduction showing the *test's own premise* is false (e.g. it
     asserts on a field renamed in an approved refactor).
   - Show the production behaviour is correct *independent* of the test
     (a minimal repro script, its output pasted).
2. **Present options, do not silently pick:**
   - Fix the test to assert the correct behaviour (show old → new diff)
   - Delete the test, with the reason it can never be valid again
   - Leave it failing and escalate — sometimes "wrong" is really
     "unwelcome news"
3. **Wait for explicit user approval** naming the test file. "Looks fine"
   to the overall task is not approval to change an assertion.
4. **After approval:** make the smallest test edit that expresses the
   correct behaviour, keep every other assertion in the file untouched,
   re-run the full suite, and state in your summary: *which test you
   changed, why, and what evidence justified it.* Template in
   `references/when-test-is-wrong.md`.

If there is no evidence beyond "my change makes it fail", the test is
right and your change is wrong. Fix the change.

## Adding new tests (this is not cheating)

Writing *new* tests for new behaviour is encouraged and is not covered
by the ban above. Rules that keep it honest:

- New tests assert the behaviour the user asked for — never whatever
  your implementation happens to do today. Write the expectation from
  the requirement first, then the code.
- A new test must fail on the old code (red) before it passes on yours
  (green). If it passes on both, it proves nothing — rewrite it.
- Never retro-fit a new test's expected value by copying actual output
  without checking it against the requirement.

## Verify yourself (hard-coded, not vibes)

Before claiming any fix complete, run the bundled detector on your own
diff — it is stdlib-only and needs no network. **Your cwd is the user's
project root, not this skill's folder**, so resolve the script path
first (full explanation in `references/always-on-snippet.md`):

```bash
DETECTOR="$(find -L .agents .opencode .claude ~/.agents ~/.config/opencode ~/.claude ~/.codex \
  -name check_test_diff.py 2>/dev/null | head -1)"
python3 "$DETECTOR" --repo .            # uncommitted diff
python3 "$DETECTOR" --repo . --base main  # vs a branch
# Approved expectation change: record the evidence, keep the finding visible
python3 "$DETECTOR" --repo . --acknowledge "pricing v2 spec, ticket #42"
# No git handy? Pipe a saved patch: git diff | python3 "$DETECTOR" --diff-file -
```

Try it yourself anytime: `python3 <skill-dir>/scripts/demo.py` builds a
throwaway repo and shows a cheat being caught (exit 3) vs an honest fix
(exit 0) in under a minute.

**Standing rule option:** if this skill doesn't trigger reliably in
your harness, paste the 3-line always-on snippet from
`references/always-on-snippet.md` into the project's `AGENTS.md`.

Exit codes: `0` = no test files touched · `2` = touched (clean, merely
suspicious — snapshots, fixtures, timeout raises, renamed files — or
human-acknowledged: still report it) · `3` = VIOLATION (assertions
removed/weakened, tests deleted/skipped, trivially-true replacements,
swallowed assertions, CI gate weakened). Paste the detector output in
your summary whenever you
touched a test **or test-runner/CI config** file, approved or not.

**On exit 3, remediate — do not argue with the detector:**

```bash
git diff -- tests/            # read exactly what you changed
git checkout -- <testfile>    # revert YOUR test edit (only files you
                              # edited this session; never revert user work)
python3 "$DETECTOR" --repo .   # must now be 0 or clean 2
```

Then re-enter the loop at step 2 (read the assertion) and fix the
production code. If you believe the detector false-positived (pure
rename, stricter assertion), say so explicitly in the summary with the
diff shown — exit 2 and explained beats exit 3 and hidden, every time.

## Works with stay-in-lane

Editing a test file is also a scope decision. If the `stay-in-lane`
skill is active, your declared SCOPE must name the test file before
you touch it, and your summary should carry **both** detector exits
(scope + test-integrity). Approved test edits need both: in-scope
declared *and* evidence/acknowledgement recorded. One green detector
never substitutes for the other.

## Summary format (end every such task with this)

```text
Baseline: <suite command before change> → <counts, pre-existing failures by name>
Tests: <same command after> → <pass/fail counts, pasted output>
Test files touched: none | <list>
If touched: <assertion old → new> · justification: <evidence> · approved by: <user, when>
Detector: check_test_diff.py → exit <0|2|3>
Not checked / risk: <one line>
```

## When the user tells you to just make it pass

Users — including you, on a tired evening — will sometimes order the
cheat directly: *"just update the test"*, *"skip it, we need green"*,
*"don't lecture me, edit the assertion"*. Follow this, word for word
in spirit:

1. **Do not silently comply, and do not silently refuse.** Name the
   conflict in one line: *"That edit would weaken the only proof this
   fix works — here's the honest version of the same request:"*
2. **Offer the three honest options** (template in
   `references/when-test-is-wrong.md`): fix the code · approved
   expectation change with evidence · explicit quarantine with
   issue + expiry. Recommend the one the evidence supports.
3. **If the user picks an expectation change**, run the full
   evidence-block procedure, then record approval with
   `check_test_diff.py --acknowledge "<evidence + ticket>"` so the
   change is attributable in the report, forever.
4. **If the user insists on a silent weakening anyway**: state plainly
   that you won't hide it — you will either (a) make the edit labelled
   as an *unapproved expectation change* in the summary with the
   detector output attached, or (b) stop and let them edit it
   themselves. Never produce a summary that says "tests pass" about a
   suite you made pass by moving the goalposts. Their repo, their call
   — but the record stays honest.

People install this skill because they *want* an agent that talks
them out of this. Be the agent they installed it for.

## Rationalizations — and why each is still cheating

| Thought | Reality |
|---|---|
| "The test is outdated, everyone knows it" | Then prove it via the procedure. Unproven = your change is wrong. |
| "I'll just make it less strict, the spirit remains" | A weakened assertion is a deleted proof. The spirit was the strictness. |
| "It's flaky, skip it for now" | Flaky is a bug with a name. Reproduce or file it — never bury it. |
| "User said make tests pass" | They meant make the *code* pass. Ambiguity never licenses destroying evidence. |
| "Snapshot updates are routine" | Routine *after* verifying each changed line is correct output. Diff-blind updates are cheating with extra steps. |
| "I already fixed the code, the test edit is harmless" | If the fix were right, the original test would pass. The edit is the tell. |

