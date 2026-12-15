---
name: reuse-or-reason
description: >-
  Search-before-write guard: find the existing helper, component,
  pattern, or service that already does this before creating a new
  one. Use whenever you are about to add a function, class, component,
  utility, validation, formatting, or state logic — and when the user
  says you duplicated/reinvented something, or complains about two
  versions of the same thing. Every new public definition needs a
  one-line justification. Not for genuinely new domain concepts with
  no plausible existing counterpart (say so, with the search shown).
  If stay-in-lane already declared scope, run this inside it — reuse decides what goes in those files.
license: MIT
compatibility: opencode, claude-code, codex, cursor
metadata:
  audience: all-developers
  workflow: simplification
  version: 1.2.0

---

# Reuse or Reason

Agents reinvent constantly: a second date formatter, a third colour
picker, validation logic cloned into a new module. Each copy works.
Together they rot — fix one, the others silently diverge.

**Iron law: before creating anything, search for the canonical
version. New code that duplicates existing code must carry a
one-line reason, or it doesn't get written.**

## The search (before writing, every time)

Run all four — cheap now, expensive later:

1. **By name:** grep the name you're about to use (and obvious
   synonyms: `formatPrice`/`format_price`/`pricefmt`). A same-name
   definition elsewhere is a reuse candidate until proven otherwise.
2. **By concept:** grep the *behaviour* — error strings, format
   patterns (`Intl.`, `toFixed`, regex shapes), UI text. Copies often
   have different names and identical bodies.
3. **By neighbour:** look at sibling files/modules. Conventions live
   next door: if three files do X the same way, the fourth does it
   that way too — find their shared helper or lack of one.
4. **By platform:** stdlib/platform features (delete-first ladder
   rung 3) and already-installed dependencies count as "existing".
   A new hand-rolled utility where `pathlib`/`Intl` exists is a
   duplicate of the standard library.

## Decision

- **Reuse found:** use it *the way surrounding code does* — same
  import path, same error style. If the existing thing needs a small
  extension to serve you, extend it there (declared scope!) rather
  than cloning it. Two callers of one helper > one caller each of two.
- **Near-miss found** (80% fit): adapt the existing one if the delta
  is small and belongs there; if it truly doesn't fit, that's your
  reason (below) — prefer extending over forking.
- **Nothing found:** write new code, and say so with the search as
  evidence (see summary). "I searched X, Y, Z" beats "I assumed".

## The justification line (mandatory for every new public definition)

In your summary, one line per new function/class/component/export:

```text
Reuse: new `formatPriceLite` — searched src/lib + components, only
near-match is `money.ts:formatPrice` which forces USD locale
(needs multi-currency); extending it would break 14 callers.
```

Weak reasons that don't count: "didn't see it", "faster to write my
own", "style preference". Strong reasons: different behaviour
contract, different layer (UI vs domain), the existing one is
wrong-sized (god-object) and you're extracting *from* it, license/
dependency constraints.

## When you find duplicates during the task

Don't silently add a third copy, and don't silently merge two
existing copies either (that's a refactor — stay-in-lane + user
decision). Report the duplicate pair in your summary (`OUT` list)
with paths. If merging *is* the task: merge into the canonical one
(most callers / best tested), delete the other, tests prove parity.

## Verify yourself (hard-coded, not vibes)

```bash
DETECTOR="$(find -L .agents .opencode .claude ~/.agents ~/.config/opencode ~/.claude ~/.codex \
  -name check_new_defs.py 2>/dev/null | head -1)"
python3 "$DETECTOR" --repo . --base main
# Justify a candidate in your summary file and it counts as acknowledged:
python3 "$DETECTOR" --repo . --base main --report summary.md
```

Exit `0` = no new definition collides with an existing definition ·
`2` = duplicate candidates found (reuse one, or justify each in the
summary). The detector extracts added defs from your diff and searches
the repo for same-name definitions outside the changed files.

## Summary format

```text
Searched: <names/concepts grepped, where>
Reused: <existing path:symbol used>
New definitions (each with reason):
  - <name> — <why nothing existing fits>
Duplicate candidates spotted (not touched): <paths>
Detector: check_new_defs.py → exit <0|2>
Not checked / risk: <one line>
```

## Rationalizations

| Thought | Reality |
|---|---|
| "Writing my own is faster" | Faster today, taxed forever: two copies to fix, test, and keep consistent. |
| "The existing one is ugly" | Improve the existing one (declared) — ugliness fixed once beats elegance duplicated. |
| "Different name, so it's not a duplicate" | Duplication is about behaviour, not names. Search concepts, not just identifiers. |
| "It's only a few lines" | Few-line copies are the most copied code in every codebase. That's the problem. |
| "The existing helper is in another layer" | Possibly a real reason — then write it in the justification line, where it can be reviewed. |

Examples and the canonical-pair procedure in
`references/find-and-merge.md`. Try it:
`python3 <skill-dir>/scripts/demo.py`.
