---
name: delete-first
description: >-
  Subtraction-first guard: before adding code, delete what is dead,
  duplicated, or replaceable by existing/stdlib/platform features.
  Use on refactors, cleanups, bug fixes that tempt a new helper/wrapper/
  layer, and whenever the user says simplify, shrink, remove bloat,
  over-engineered, or "just delete it". End with net lines added vs
  removed. Not for new features whose behaviour is genuinely new (say
  so explicitly), or deletions the user has not approved when the code
  may still be live — verify usage first, always.
license: MIT
compatibility: opencode, claude-code, codex, cursor
metadata:
  audience: all-developers
  workflow: simplification
  version: 1.1.0
---

# Delete First

The best code is the code that no longer exists. Agents reach for
addition because addition is visible: a new helper, a new wrapper, a
compatibility layer, a config flag. Deletion is invisible in the diff
stat — which is exactly why it must be attempted first, on purpose,
with numbers.

**Iron law: before writing anything new, list what you will delete,
merge, or reuse instead. A fix whose diff only grows is a smell to
justify, not a default.**

## The deletion ladder (run top-down, stop at first rung that works)

1. **Does it need to exist?** Dead spec behaviour, unused option,
   feature nobody asked for → delete the request, name it in one line.
2. **Already handled somewhere?** Search for an existing helper,
   component, pattern, or service doing this (reuse-or-reason skill).
   Use it as-is; delete your planned duplicate before writing it.
3. **Standard library / platform native?** `<input type="date">` beats
   a date-picker library + wrapper; `pathlib` beats a custom joiner;
   CSS beats JS. Delete the dependency and its wrapper.
4. **Mergeable duplicate?** Two near-identical functions/branches →
   one function, two call sites. Deletion measured in lines *and* concepts.
5. **Replaceable by deletion?** The "fix" is removing the broken
   feature path, the redundant check, the legacy branch — not adding
   a guard around it.
6. **Only then: write the minimum new code** that survives rungs 1–5.
   Minimum = fewest lines *and* fewest new concepts/files.

## Procedure

1. **Measure first.** `git diff --stat` habits start now: know the
   current size of what you'll touch (`wc -l`, file list). You cannot
   shrink what you haven't measured.
2. **Deletion candidates list** before editing: dead code (prove
   unused: grep all callers; dynamic dispatch/config references
   count as usage), duplicates, wrappers that only forward, config
   flags with one value, abstractions with one implementation.
3. **Verify before you delete.** Grep callers, tests, configs,
   templates, docs, CI. A "dead" export used by string name in a
   template is live. If unsure, don't delete — report it as a
   candidate in OUT (stay-in-lane rules still govern *where*).
4. **Delete in the open.** Deletions land in the same diff as the
   replacement, so reviewers see the trade. No stealth deletions in
   a "fix" PR without the list above them.
5. **Re-run the checks** (dont-touch-the-tests + show-your-work
   rules): the suite must pass with *less* code. A deletion the
   tests don't notice surviving is the best kind of proof.
6. **Report the net.** Always end with added/removed/net from the
   detector below. Net-positive is allowed — *unexamined* is not.

## Verify yourself (hard-coded, not vibes)

```bash
DETECTOR="$(find -L .agents .opencode .claude ~/.agents ~/.config/opencode ~/.claude ~/.codex \
  -name check_net_lines.py 2>/dev/null | head -1)"
python3 "$DETECTOR" --repo . --mode refactor   # refactor: net line count must not grow
python3 "$DETECTOR" --repo . --mode fix        # fix: warn on big purely-additive diffs
python3 "$DETECTOR" --repo . --mode feature    # feature: net reported, no growth budget
python3 "$DETECTOR" --repo . --mode refactor --fail-on-positive  # CI gate: exit 3 if net grows
```

Exit `0` = net acceptable for the mode · `2` = warning (growth or
purely-additive diff — justify it in the summary or delete more).

## Summary format

```text
Deleted: <paths/symbols — proof of unused: grep evidence>
Merged/replaced: <duplicate → canonical>
Added (only what survived the ladder): <files>
Net: +<added> −<removed> = <net> (check_net_lines.py --mode <mode> → exit <0|2>)
Kept-but-tempting (reported, not deleted): <candidates + why unsure>
Not checked / risk: <one line>
```

## Rationalizations

| Thought | Reality |
|---|---|
| "Deleting is risky, adding is safe" | Addition is *new* risk installed forever. Deletion with grep proof + green tests is the safer change. |
| "Keep it for backwards compat" | Compat for whom? No caller = no compat. (See replace-dont-patch.) |
| "This abstraction will be needed soon" | YAGNI's graveyard is full of soon. One implementation = no abstraction yet. |
| "It's only 30 lines" | × every agent session × every repo. Small additions are how codebases drown. |
| "Refactor must grow to be clean" | A refactor that only grows is a rewrite wearing a costume. |

Full ladder examples in `references/deletion-ladder.md`.
Try it: `python3 <skill-dir>/scripts/demo.py`.
