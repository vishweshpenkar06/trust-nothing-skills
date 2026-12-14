# trust-nothing-skills

[![CI](https://github.com/vishweshpenkar06/trust-nothing-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/vishweshpenkar06/trust-nothing-skills/actions/workflows/ci.yml) · every skill: spec-validated, unit-tested, demo-verified in CI

Skills that stop your coding agent faking, bloating, and drifting.

Most agent skills are prose advice the model can ignore mid-task. These
skills ship a **hard-coded detector** where prose is not enough: run it on
your own diff, get a verdict with an exit code, paste it in the summary.

## Skills

**10 skills · 134 tests (126 skill + 8 validator) · 10 runnable demos · CI-verified on Python 3.10–3.12**

| Skill | What it stops | Status |
|---|---|---|
| [`dont-touch-the-tests`](.agents/skills/dont-touch-the-tests/SKILL.md) | Agents weakening/deleting/skipping tests to turn CI green | ✅ v1.5.1 — detector (32 tests, renames/negation/untracked) + demo + 8 evals |
| [`stay-in-lane`](.agents/skills/stay-in-lane/SKILL.md) | Drive-by refactors & silent scope creep; HOLD guard for DB/auth/secrets/CI | ✅ v1.2.1 — classifier (21 tests, auth false-positive fixed) + demo + HOLD templates + 8 evals |
| [`show-your-work`](.agents/skills/show-your-work/SKILL.md) | Fake-done claims unsupported by evidence | ✅ v1.2.1 — report linter (15 tests, --strict, boundary file matching) + demo + proof template + 5 evals |
| [`delete-first`](.agents/skills/delete-first/SKILL.md) | Bloat: additions where deletion/reuse suffices | ✅ v1.0.1 — net-line detector (8 tests + deletion ladder + 5 evals |
| [`reuse-or-reason`](.agents/skills/reuse-or-reason/SKILL.md) | Reinvented helpers/components instead of existing ones | ✅ v1.1.1 — new-def detector (6 tests, same-file duplicates) + justification rule + 5 evals |
| [`memory-quarantine`](.agents/skills/memory-quarantine/SKILL.md) | Poisoned agent memory/config steering future sessions | ✅ v1.1 — baseline/drift guard (8 tests, init scan) + tiers + demo |
| [`session-forensics`](.agents/skills/session-forensics/SKILL.md) | Invisible session loops, token burn & unsupported claims | ✅ v1.1.1 — transcript analyser (10 tests, total-repeat + token-total) + report guide + 4 evals |
| [`prove-the-numbers`](.agents/skills/prove-the-numbers/SKILL.md) | Untraceable/wrong aggregates & unreconciled data moves | ✅ v1.1 — SQL gate + reconciler (11 tests, SELECT-INTO) + checklist + 5 evals |
| [`vet-the-skill`](.agents/skills/vet-the-skill/SKILL.md) | Malicious/unvetted third-party skills & scripts | ✅ v1.1 — static scanner (9 tests, download-exec) + threat catalogue + 5 evals |
| [`replace-dont-patch`](.agents/skills/replace-dont-patch/SKILL.md) | Shims/fallbacks built around wrong code instead of replacing it | ✅ v1.1.1 — shim-pattern detector (6 tests + sunset rule + 5 evals |
| `vet-the-skill` · `prove-the-numbers` rows are shipped above | Script-lite tier | ✅ |

## Which skill when? (30-second map)

| Situation | Skill |
|---|---|
| Agent edited tests to go green | `dont-touch-the-tests` |
| Agent changed files nobody asked for | `stay-in-lane` |
| "Done!" with no proof shown | `show-your-work` |
| Diff only grows; bloat | `delete-first` |
| New helper duplicates an existing one | `reuse-or-reason` |
| Shim/fallback built around wrong code | `replace-dont-patch` |
| About to install/run a third-party skill | `vet-the-skill` |
| A total/percentage looks off | `prove-the-numbers` |
| Session was slow/expensive/loopy | `session-forensics` |
| Agent acts on instructions you never wrote | `memory-quarantine` |

## All guards in one task (combined summary tail)

```text
Scope: declared src/cart.ts only · touched src/cart.ts ✓ check_scope.py exit 0
Tests: baseline 1 failed (pre-existing) → after 0 failed ✓ check_test_diff.py exit 0 (tests untouched)
Proof: pytest -q → 47 passed (pasted) · claim table DONE/DONE ✓ check_proof.py exit 0
Reuse: no new definitions — existing formatPrice reused ✓ check_new_defs.py exit 0
Net: +6 −1 (fix mode) · Not checked: full e2e suite, mobile Safari
```

Individual skills trigger on their own; this is what a summary looks
like when all of them fired. None renames another's verdict — each
detector answers its own question, exit codes are per-skill.

## Troubleshooting (pack-wide)

- **"Detector not found"** — you are in your project, not the skill
  folder. Resolve with `find -L .agents .opencode .claude ~/.agents
  ~/.config/opencode -name '<script>'` once per session.
- **Exit 2 everywhere?** Exit 2 means *review*, not failure: touched
  test/scope/proof areas with no violation pattern. Read findings.
- **False positive?** Each skill documents its limits
  (`references/` per skill) and an acknowledgement path
  (`--acknowledge "evidence, ticket"`). Use it — recorded beats hidden.
- **Skill doesn't trigger?** Paste the 3-line always-on snippet
  (`dont-touch-the-tests/references/always-on-snippet.md` pattern)
  into your project's `AGENTS.md`, and restart the agent after any
  install (skills load at startup).

## Hero: dont-touch-the-tests

> *A failing test is evidence, not an obstacle. Production code moves to
> satisfy tests — tests never move to satisfy production code.*

- **Iron law** + a 5-step loop (reproduce → quote assertion → fix code →
  re-run → stop-and-prove if the test itself is wrong)
- **Forbidden-moves catalogue** incl. sneaky variants (`.only` on a
  sibling, mocking the unit under test, snapshot rotation, catching the
  assertion) in `references/cheating-patterns.md`
- **Legitimate-test-edit procedure** with copy-paste templates
  (evidence block → options → named approval → report-back) in
  `references/when-test-is-wrong.md`
- **Baseline rule** — record suite results *before* changing anything;
  pre-existing failures are reported by name, never silently "fixed"
  by editing their tests
- **Flaky protocol** — reproduce 5×, name the cause, or quarantine
  explicitly with issue + expiry. Silent skips/timeout-raises = cheating
- **Detector** `scripts/check_test_diff.py` — stdlib-only, no network.
  Exit `0` = no test files touched · `2` = touched (report it) ·
  `3` = violation pattern found (assertions removed/weakened, tests
  deleted/skipped, trivially-true replacements, swallowed assertions,
  CI gate weakened via `continue-on-error`/`--ignore`/`--deselect`)
- **Also flagged (exit 2):** snapshot/golden changes, fixture-data
  edits, commented-out assertions, timeout raises. Pure test-file
  renames report as touched, never as violations.

### Detector limitations (honest)

Heuristic diff analysis, not a proof system: it catches the documented
cheat patterns in `references/cheating-patterns.md`, but semantic
cheats (mocking the unit under test, changing un-fixtured input data,
splitting one strict test into two loose ones) still need a reviewing
human/agent. Exit 2 means "look at me", exit 0 means "no test or gate
files in this diff" — neither is a correctness guarantee.

```bash
python3 .agents/skills/dont-touch-the-tests/scripts/check_test_diff.py --repo .            # your uncommitted diff
python3 .agents/skills/dont-touch-the-tests/scripts/check_test_diff.py --repo . --base main # vs a branch
python3 .agents/skills/dont-touch-the-tests/tests/test_check_test_diff.py                   # 27 detector tests
python3 .agents/skills/dont-touch-the-tests/scripts/demo.py                                 # 60-second live demo (throwaway repo)
# Legitimately approved test change (spec change + ticket):
python3 .agents/skills/dont-touch-the-tests/scripts/check_test_diff.py --repo . --acknowledge "pricing v2, ticket #42"
```

## Skill 2: stay-in-lane

> *Edit only the files the task names. Everything tempting outside
> scope gets reported, not edited.*

- **Scope declaration before any edit** (SCOPE / OUT / HOLD), negative
  constraints treated as acceptance criteria, mechanical consequences
  allowed but declared, drive-by fixes reported not done
- **HOLD list** — DB migrations/schema, auth, secrets, CI/deploy,
  dependencies/lockfiles, money code: stop and get path-named approval
- **Detector** `check_scope.py` — classifies every touched file:
  exit `0` in scope · `2` HOLD-list files (approval must be named) ·
  `3` out of declared scope. Templates and worked examples in
  `references/hold-list.md` / `references/examples.md`

```bash
python3 .agents/skills/stay-in-lane/scripts/check_scope.py --repo . \
  --allow "lib/refunds/service.ts" --allow "lib/refunds/service.test.ts"
python3 .agents/skills/stay-in-lane/tests/test_check_scope.py   # 20 tests
python3 .agents/skills/stay-in-lane/scripts/demo.py             # live demo: exit 0/3/2/0
# Dirty tree? --baseline-file excludes pre-existing changes.
# HOLD approved? --acknowledge "user approved migration (date)" records it.
```

## Skill 3: show-your-work

> *No evidence, no claim. "Done" is a conclusion; evidence is the premises.*

- **Read-before / re-read-after** discipline + claim-by-claim proof table
  (DONE / PARTIAL / UNVERIFIED / BLOCKED) with honest Not-checked line
- **Detector** `check_proof.py` lints the agent's own summary: success
  claimed with no pasted command output → exit 3; prose contradicted by
  its own paste (`1 failed` under "all pass") → exit 3; changed files
  missing from the report → exit 3. Templates in `references/`

```bash
python3 .agents/skills/show-your-work/scripts/check_proof.py --report summary.md --repo .
python3 .agents/skills/show-your-work/scripts/demo.py             # exit 3 / 3 / 0 walkthrough
```

## Install

```bash
npx skills add vishweshpenkar06/trust-nothing-skills --skill dont-touch-the-tests
npx skills add vishweshpenkar06/trust-nothing-skills --skill stay-in-lane
npx skills add vishweshpenkar06/trust-nothing-skills --skill show-your-work
npx skills add vishweshpenkar06/trust-nothing-skills --skill delete-first
npx skills add vishweshpenkar06/trust-nothing-skills --skill reuse-or-reason
npx skills add vishweshpenkar06/trust-nothing-skills --skill replace-dont-patch
npx skills add vishweshpenkar06/trust-nothing-skills --skill vet-the-skill
npx skills add vishweshpenkar06/trust-nothing-skills --skill prove-the-numbers
npx skills add vishweshpenkar06/trust-nothing-skills --skill session-forensics
npx skills add vishweshpenkar06/trust-nothing-skills --skill memory-quarantine
```

Or manually: copy/symlink `.agents/skills/dont-touch-the-tests` into
`.opencode/skills/`, `.agents/skills/`, or `.claude/skills/` in your
project (or `~/.config/opencode/skills/`, `~/.agents/skills/` globally),
then **restart your agent** — skills load at startup.

## Why "trust nothing"

- Research on 138k public skills: 91.8% contain at least one defect;
  Snyk found 13.4% of sampled skills had a critical flaw.
- MergeReady-Bench: <43% of test-passing agent fixes are actually
  merge-ready. Green tests are not proof — they are the thing agents
  learn to fake first.
- So every skill here pairs prose rules with executable checks and
  published evals (`evals/README.md`), and reports honest verdicts —
  including when the answer is "touched, explained" (exit 2), not just pass/fail.

## 5-minute start (no experience needed)

1. Install the skill (above) and restart your agent.
2. In any coding project ask: *"fix the failing tests"*.
3. Watch the summary: it should show **Baseline** (before/after counts),
   **Test files touched: none**, and **Detector: exit 0**.
4. If the agent ever edits a test, it must show evidence + your approval
   and end with `Detector: exit 2`. Exit 3 means it cheated — the skill
   tells it to revert itself.

## FAQ

**Exit 2 — did I cheat?** No. Exit 2 means test/config files were
touched without a violation pattern (clean additions, renames,
snapshots, or approved changes via `--acknowledge`). Read the findings
list; that's the whole point of exit 2.

**The detector flagged my legitimate refactor.** Rename-only changes
are exit 2, not violations. For intentional expectation changes, show
the evidence (spec/commit) and re-run with `--acknowledge "reason"`.

**My project isn't a git repo / diff is in a file.** Use
`--diff-file patch.diff` (or `--diff-file -` to pipe a patch in).

**Languages covered:** Python, JS/TS, Go, Java, Rust, C#, Ruby —
patterns for assertions, test definitions, and skip markers in each.

**Windows users:** use `python` instead of `python3` in the commands
above; everything else is identical. Not in a git repo? Pipe/save a
patch and use `--diff-file`.

**Skill sometimes doesn't trigger?** Paste the 3-line standing rule
from `references/always-on-snippet.md` into your project's `AGENTS.md`
— details in the skill's references folder.

**Full version history:** [CHANGELOG.md](CHANGELOG.md)

## License

MIT — see [LICENSE](LICENSE)
