---
name: replace-dont-patch
description: >-
  Replace-don't-patch guard: when fixing a wrong implementation,
  replace it and retire the old one instead of layering shims,
  fallbacks, and compatibility wrappers around it. Use when correcting
  a broken/wrong implementation, when you catch yourself adding a
  "legacy", "compat", "fallback", or "for backwards compatibility"
  branch, and when the user says the agent built around the mistake.
  Compat layers are allowed only for published external contracts
  (public APIs, persisted data, user config) with a migration path
  and a sunset date — never for internal code. Not for patching data,
  config values, or one-line typos where no implementation is wrong.
license: MIT
compatibility: opencode, claude-code, codex, cursor
metadata:
  audience: all-developers
  workflow: simplification
  version: 1.2.0
---

# Replace, Don't Patch

Agents rarely delete their mistakes — they build around them. Wrong
implementation stays, wrapped in fallbacks, shims, feature flags,
"legacy paths", and try/except archaeology. Every layer is forever:
future agents must reason about code that exists only because a past
agent was too polite to remove it.

**Iron law: fix by replacing. The wrong implementation gets retired
in the same diff — references, comments, docs, and all. A shim around
internal code is a failure, however green the tests.**

## The procedure (every "fix the wrong implementation" task)

1. **Name the wrong thing precisely.** The function/class/path that
   is incorrect, in one line. If you can't name it, you're patching
   symptoms — go find the root cause first (dont-touch-the-tests loop
   applies: reproduce before editing).
2. **Find every reference.** Grep callers, tests, templates, configs,
   docs. The replacement list *is* your scope (declare it with
   stay-in-lane). References you miss become dangling shims later.
3. **Write the replacement** with the correct behaviour, in the
   canonical place (reuse-or-reason: extend the existing home, don't
   clone it next door).
4. **Repoint every caller** to the replacement. Internal callers move
   in this diff — no "both paths must keep working" for code only
   this repo calls.
5. **Delete the old implementation.** Function, flag branch, fallback,
   compat comment, docs section. If deletion scares you, that's data:
   a reference exists that step 2 missed. Go find it.
6. **Prove parity-or-better:** tests for the old behaviour that should
   survive still pass (updated only via dont-touch-the-tests procedure);
   tests encoding the *wrong* behaviour are replaced, with evidence.

## The shim smell test

You are patching-around instead of replacing if your diff adds any of:

- `legacy`, `compat`, `shim`, `fallback`, `for backwards compatibility`,
  "keep old behaviour", version-check branches (`if v1 … else …`) for
  *internal* callers
- A wrapper whose body is one delegation to the thing it wraps
- try/except that falls back to the old path on error
- A feature flag whose only purpose is switching between your new
  code and the wrong code it replaces
- Comments explaining why the old code still exists "just in case"

The bundled detector flags these patterns in your diff. Exit 2 means:
justify with a real external contract (below) or unwind the shim.

## Legitimate compatibility (the short exception list)

A compat layer is justified only when the old behaviour is a contract
with parties outside this repo's next commit:

- **Published/public APIs** (semver'd libraries, HTTP APIs with
  external clients): keep old surface, add deprecation notice +
  migration guide, **sunset date in a comment the detector summary
  repeats**. "Public" means strangers depend on it — not "another
  file in this repo calls it".
- **Persisted data:** old formats in databases/files users already
  have. Migrate on read *once*, write only new format; retire the
  reader when a migration window passes (date it).
- **User config files** on disk with old keys: read-and-normalise with
  a warning, write new keys, date the removal.

Even then: the shim is temporary, dated, and summarised as debt with
a removal trigger. An undated shim is just litter with a excuse.

## Verify yourself (hard-coded, not vibes)

```bash
DETECTOR="$(find -L .agents .opencode .claude ~/.agents ~/.config/opencode ~/.claude ~/.codex \
  -name check_shims.py 2>/dev/null | head -1)"
python3 "$DETECTOR" --repo . --base main
```

Exit `0` = no shim patterns added · `2` = shim patterns found
(justify with an external contract + sunset date, or unwind).

## Summary format

```text
Replaced: <old path/symbol> → <new path/symbol>
Retired: <deleted files/symbols/branches — reference grep evidence>
Callers repointed: <count/list>
Shims kept: none | <path — external contract + sunset date>
Detector: check_shims.py → exit <0|2>
Not checked / risk: <one line>
```

## Rationalizations

| Thought | Reality |
|---|---|
| "Keep both paths, safer" | Two paths = two behaviours to test forever. Safety is one correct path + tests. |
| "Someone might still use the old one" | Grep proves who. "Might" is not a caller. |
| "A flag lets us roll back" | Flags between old/new *implementations* are how wrong code becomes load-bearing. Rollback = git revert. |
| "External clients depend on it" | Then it's the exception — name the contract and the sunset date, or it doesn't count. |
| "Deleting is a bigger diff" | Bigger now, smaller forever. The shim diff never stops growing interest. |

Worked examples in `references/replace-examples.md`. Try it:
`python3 <skill-dir>/scripts/demo.py`.
