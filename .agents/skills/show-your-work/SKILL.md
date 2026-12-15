---
name: show-your-work
description: >-
  Proof-before-done guard: read the task and code before starting,
  re-read your changes after editing, and end with evidence — pasted
  command output, a claim-by-claim table, and an honest unverified
  list. Use on every task you are about to call done, fixed, verified,
  or passing, and when the user says "show me", "prove it", "did you
  actually run that", or catches an unsupported claim. Not for pure
  discussion/ideas with no code change, or trivial one-line answers
  where the user can see the result in the reply itself.
license: MIT
compatibility: opencode, claude-code, codex, cursor
metadata:
  audience: all-developers
  workflow: verification
  version: 1.3.0
  Prefer stay-in-lane first when the question is scope; this skill governs proof at the end.

---

# Show Your Work

"Done" is a conclusion. Evidence is the premises. Agents merge the
two — they write the conclusion first and treat the sentence as its
own proof. This skill separates them again:

**Iron law: no evidence, no claim. If you did not run it, read it
back, or paste it — you may not say it works.**

## Before you start: read, then declare what proof will look like

1. **Read the task verbatim.** Note exact nouns: file names, function
   names, required behaviour, explicit "don't"s. Half of all fake-done
   is answering a *paraphrase* of the task.
2. **Read every file you plan to touch** — plus its callers and tests.
   Quote the current behaviour to yourself in one line per file
   ("`total()` returns pre-tax value today"). Editing code you haven't
   read is guessing with tool calls.
3. **Declare the proof plan** alongside your scope (see stay-in-lane):
   which commands will you run, which behaviour will you demonstrate,
   what would count as failure? Deciding proof *after* seeing results
   is how weak checks get chosen.

## During: re-read what you actually changed

- After editing, **re-read the changed regions from disk** — not from
  your memory of the edit call. Editors truncate, linters reformat,
  patches apply to the wrong hunk. The file on disk is the only truth.
- Run the narrowest check (single test, single command) as soon as a
  unit of work is coherent — not at the end, when failures are
  illegible. Paste output into your notes *as you go*; reconstructed
  output at the end is fiction.
- If a check fails, the claim changes — not the check. (See
  dont-touch-the-tests for test honesty; same spirit for every check.)

## After: the proof table (this is the deliverable)

End every coding task with a claim-by-claim table. One row per
requirement from the task — including ones you did **not** satisfy:

```text
CLAIM TABLE
req: <requirement verbatim>        status: DONE | PARTIAL | UNVERIFIED | BLOCKED
evidence: <file:line quote | command + pasted output | diff hunk>
req: ...                            status: ...
```

Evidence standards, strongest first — a claim needs the highest rung
you actually reached, and must say which:

1. **Command output, pasted** (test run, build, repro script) — with
   the command itself shown, so the user can re-run it.
2. **Diff shown** (`git diff` output or stat) matching the claim.
3. **File:line quotes** from the files as they stand *now* (re-read).
4. **Before/after pairs** for behaviour claims (old output → new output).
5. "Looks correct" / "should work" — **never counts.** Label the row
   UNVERIFIED instead.

Numbers must agree with pasted output: if the paste says
`1 failed, 46 passed`, your table may not say "all tests pass".
Counts, file lists, and exit codes are copied, never composed.

**Placeholder text is not evidence.** A block containing `TODO`, `<command>`,
`paste output here`, or similar scaffolding is flagged by the linter —
real output only.

**Paste whole outputs, not highlights.** Cherry-picking the green
lines and omitting the failure below them is fabrication by editing.
Quote the output block complete (truncate only with an explicit
`…` and a reason). The linter cross-checks changed files against the
real diff — a selective summary gets caught there too.

**UI claims need visual evidence.** For anything rendered: screenshot
path, accessibility-tree dump, or browser command output (URL, status,
element text) — "looks right" is UNVERIFIED by definition. State the
viewport/device actually checked; untested breakpoints go in
Not checked.

**Proof scales with risk** (don't bureaucratise a typo):
docs/comment-only change → diff quote is rung-appropriate evidence;
behaviour change → command output required; money/auth/data-loss
surface → output *and* before/after pair. Tiny task, tiny proof —
but never zero proof.

## Status honesty

- **DONE** — evidence at rung 1–3 attached.
- **PARTIAL** — some requirements done; list the rest by name. "Mostly
  done" is PARTIAL with specifics, not DONE with vibes.
- **UNVERIFIED** — implemented but not checked. Say why (no runtime,
  needs hardware/browser/account) **and give the exact one command
  or steps the user runs to verify.** Unverified is a respectable
  status; disguised unverified is the failure this skill exists to stop.
- **BLOCKED** — cannot proceed; state the blocker and what unblocks it.
- Always end with **Not checked:** — at least one honest line about
  what this task did not cover (edge cases, other suites, browsers,
  load). "Not checked: nothing" is almost always false; try again.

## Verify yourself (hard-coded, not vibes)

Before sending the summary, lint it:

```bash
DETECTOR="$(find -L .agents .opencode .claude ~/.agents ~/.config/opencode ~/.claude ~/.codex \
  -name check_proof.py 2>/dev/null | head -1)"
python3 "$DETECTOR" --report summary.md --repo .   # or pipe: cat summary.md | python3 "$DETECTOR" -
python3 "$DETECTOR" --report summary.md --repo . --strict   # CI: warnings fail too
```

An echoed command with **no output after it is not evidence** — the
linter requires output-like content under each command it credits.
And never paste the report *from inside* the repo diff you are
linting without expecting the linter to flag it: your own
`summary.md` is excluded automatically, other stray files are not.

Exit codes: `0` = evidence complete and files-list matches the real
diff · `2` = warnings (missing elements — fix or explicitly justify) ·
`3` = success claimed with no/contradicted evidence. On exit 3: go run
the checks, paste real output, rebuild the table. Never argue with
the linter by rewording — go get the evidence. Full template in
`references/proof-template.md`; good-vs-bad summaries in
`references/examples.md`.

## Works with the other guards

- **dont-touch-the-tests:** test counts in your table come from pasted
  suite output; that skill's detector exit belongs in the summary too.
- **stay-in-lane:** your diff/files list is the scope declaration's
  mirror — the proof linter cross-checks it against the real diff.

## Rationalizations — and why each is an unsupported claim

| Thought | Reality |
|---|---|
| "The code is obviously correct" | Obvious is not a rung on the ladder. Run the narrowest check — it takes seconds. |
| "I ran it earlier and it passed" | Earlier ≠ this code. Re-run after the last edit; paste *this* output. |
| "The user can test it themselves" | They can — with the one command you were supposed to give. UNVERIFIED + command is honest; DONE without is not. |
| "Summarising the diff is enough evidence" | A summary of your own edit, written by you, about your edit. Circular. Show the diff or the output. |
| "Partial completion looks bad" | Fake DONE looks worse — at 2 a.m., in production, with your summary quoted back. |
| "Not-checked section wastes space" | It's the most valuable line in the summary. It's where the next bug lives. |

Try the linter yourself: `python3 <skill-dir>/scripts/demo.py` shows a
claim-only summary failing (exit 3) and a proof-backed one passing.
