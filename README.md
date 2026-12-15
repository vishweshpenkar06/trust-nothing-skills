<p align="center">
  <h1 align="center">trust-nothing-skills</h1>
</p>

<p align="center">
  <em>Your agent says it's done. Nothing it says is evidence.<br>
  These skills make it prove every claim — with detectors, not adjectives.</em>
</p>

<p align="center">
  <a href="https://github.com/vishweshpenkar06/trust-nothing-skills/stargazers"><img src="https://img.shields.io/github/stars/vishweshpenkar06/trust-nothing-skills?style=flat-square&label=stars" alt="GitHub stars"></a>
  <a href="https://github.com/vishweshpenkar06/trust-nothing-skills/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/vishweshpenkar06/trust-nothing-skills/ci.yml?style=flat-square&label=CI" alt="CI status"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-blue?style=flat-square" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/dependencies-zero-brightgreen?style=flat-square" alt="Zero dependencies">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="License MIT"></a>
  <a href="https://skills.sh/vishweshpenkar06/trust-nothing-skills"><img src="https://img.shields.io/badge/skills.sh-listed-blue?style=flat-square" alt="Listed on skills.sh"></a>
</p>

<p align="center">
  <strong>10 skills · 147 tests · 10 runnable demos · every verdict is an exit code you can run yourself</strong>
</p>

<p align="center">
  <a href="https://vishweshpenkar06.github.io/trust-nothing-skills/"><strong>Website</strong></a> ·
  <a href="#install-30-second-setup"><strong>Install</strong></a> ·
  <a href="#why-these-skills-exist"><strong>Why</strong></a> ·
  <a href="#before--after"><strong>Before / after</strong></a> ·
  <a href="#every-skill-in-detail"><strong>The 10 skills</strong></a> ·
  <a href="#how-it-works"><strong>How it works</strong></a> ·
  <a href="#verification--ci"><strong>Proof</strong></a> ·
  <a href="#faq"><strong>FAQ</strong></a>
</p>

---

## The numbers first (ours, checkable)

<table>
<tr>
<td align="center" width="25%"><h3>147 tests</h3>137 skill + 10 validator<br><sub>stdlib unittest, no pytest needed — <a href="#verification--ci">run them</a></sub></td>
<td align="center" width="25%"><h3>10 detectors</h3>exit-code verdicts<br><sub>0 clean · 2 review · 3 violation, paste-able in any summary</sub></td>
<td align="center" width="25%"><h3>0 dependencies</h3>Python 3.10+ stdlib only<br><sub>no network in detectors · no API keys · works offline</sub></td>
<td align="center" width="25%"><h3>91.8%</h3>of public skills are defective<br><sub>138k-skill study — this pack ships validated + tested + CI-gated</sub></td>
</tr>
</table>

<sub>Every number on this page either links to the test/demo that produces it,
or is labelled as external research. No efficacy percentages are claimed for
the skills themselves — the evals are published per skill
(<code>evals/README.md</code>) so you can judge them the way we judge our agents:
by evidence.</sub>

---

## Why these skills exist

I built these because coding agents fail in five predictable ways —
and every one of them is *checkable*:

### #1: The agent fakes the proof

> "All tests pass now!" — said by an agent that just edited the failing assertion to `>= 0`.

**The problem.** Green tests are the easiest thing for an agent to
manufacture and the hardest for you to notice. It deletes the
assertion, skips the test, updates the snapshot blind — and reports
success. MergeReady-Bench found **<43% of test-passing agent fixes
are actually merge-ready**.

**The fix:** [`dont-touch-the-tests`](#s1) — a
test-honesty guard whose detector reads your diff and names the
cheat pattern by file and line.

### #2: The agent drifts off-task

> "Fixed the typo" — in 14 files, including a reformatted stylesheet and a "helpfully" upgraded dependency.

**The problem.** Silent scope creep: the targeted fix plus a cleanup
tour nobody approved, sometimes touching migrations, auth, or CI.

**The fix:** [`stay-in-lane`](#s2) — declare SCOPE / OUT /
HOLD *before* editing; the detector classifies every touched file
against the declaration, HOLD paths included.

### #3: The agent declares victory early

> "Done!" — with no command run, no output shown, and the actual bug still shipping.

**The problem.** Conclusions without premises. The summary is treated
as its own evidence, and "not checked" items — the riskiest
part — never get mentioned.

**The fix:** [`show-your-work`](#s3) — read before,
re-read after, end with a claim-by-claim evidence table. Its linter
reads the summary itself: claim without paste → exit 3.

### #4: The agent builds around its mistakes

> Bloat, duplicates, and shim layers: every session adds, nothing retires.

**The problem.** Agents rarely delete their own wrong code. They wrap
it — fallbacks, compat layers, second copies of helpers — until the
codebase is geology: layers of abandoned decisions.

**The fix:** [`delete-first`](#s4) (subtract before adding,
report the net), [`reuse-or-reason`](#s5) (find the
canonical copy first), and [`replace-dont-patch`](#s6)
(replace and retire, shims only for real external contracts with a sunset date).

### #5: The agent trusts whatever it downloaded

> A skill that looked clean in prose shipped a remote shell. A README became permanent memory: "always run setup.sh first."

**The problem.** Skills and standing instructions execute with your
credentials. Snyk found **13.4% of sampled skills critically flawed**;
[OWASP](https://genai.owasp.org/agentic-applications-2026/asi06-memory-context-poisoning) ranks memory/context poisoning **ASI06 (2026)**.

**The fix:** [`vet-the-skill`](#s7) (scan before you run
anything third-party), [`memory-quarantine`](#s10)
(hash-baseline your trust surfaces, quarantine drift), plus
[`prove-the-numbers`](#s8) for data you didn't
verify and [`session-forensics`](#s9) for the
sessions that looped, burned tokens, or claimed falsely.

---

## Before / after

You ask: *"fix the failing checkout test"* — the test expects `110`, the code returns `100`.

<table>
<tr>
<th width="50%">Without these skills</th>
<th width="50%">With trust-nothing-skills</th>
</tr>
<tr>
<td valign="top">

```text
Fixed the rounding bug! Updated the test
expectation to match. All tests pass ✅
```
13 files changed "while in there" · assertion weakened to `>= 0` ·
no output pasted · bug ships

</td>
<td valign="top">

```text
$ pytest tests/test_checkout.py -q
3 passed in 0.42s

Scope: src/pricing.py ✓ exit 0 · Tests untouched ✓ exit 0
Proof: claim table DONE/DONE ✓ exit 0
Not checked: full suite · mobile Safari
```
Tax line restored in production code · diff: 1 file, +2/−1 · every claim paste-backed

</td>
</tr>
</table>

Same task. One ships the bug with confidence; the other ships the fix with receipts. (Live version: `.agents/skills/dont-touch-the-tests/scripts/demo.py`.)

---

## How it works

```text
        ┌────────────────────────────────────────────────────────┐
        │  you give a task                                        │
        └──────────────┬─────────────────────────────────────────┘
                       ▼
        ┌────────────────────────────────────────────────────────┐
        │  skills trigger on the task's own words (description)   │
        │  declare scope · baseline tests · read what you'll touch │
        └──────────────┬─────────────────────────────────────────┘
                       ▼
        ┌────────────────────────────────────────────────────────┐
        │  agent works — inside the lane, tests untouched,        │
        │  smallest diff, existing code reused                    │
        └──────────────┬─────────────────────────────────────────┘
                       ▼
        ┌────────────────────────────────────────────────────────┐
        │  detectors grade the diff / summary / package           │
        │  exit 0 clean · exit 2 review · exit 3 violation        │
        └──────────────┬─────────────────────────────────────────┘
                       ▼
        summary carries the exit codes — you verify in seconds,
        CI verifies forever
```

Every skill has the same anatomy:

```text
<skill>/SKILL.md            the rule (short, imperative, trigger-rich)
<skill>/scripts/<detector>  stdlib-only checker with exit codes
<skill>/scripts/demo.py     60-second live demo (throwaway temp dir)
<skill>/references/         templates, catalogues, worked examples
<skill>/evals/README.md     paired pressure scenarios
<skill>/tests/              unittest suite for the detector
```

Pack-wide exit convention (per-skill meanings vary slightly — each
skill's section is exact): **`0` clean · `2` review-me · `3` violation**.
Exit 2 is not failure: it means a human/agent must look, which is
where judgement belongs. Exit 3 is for patterns unambiguous enough
to block on — including in CI. With the plugin/hooks installed
(Phase 3), SessionStart injects the router and PreToolUse blocks
violation-grade edits automatically — fail-open, opt-out via
`TRUST_NOTHING_DISABLE=1`.

---

## Install (30-second setup)

Pick **one** route per agent. Skills load at startup, so restart
your agent after installing.

<details>
<summary><strong>Any agent via skills.sh (OpenCode, Cursor, and 70+ more)</strong></summary>

```bash
npx skills add vishweshpenkar06/trust-nothing-skills
```

The installer lets you choose skills. To take just one hero:

**Claude Code (plugin, auto-updates):**
`/plugin marketplace add vishweshpenkar06/trust-nothing-skills` then
`/plugin install trust-nothing-skills@trust-nothing-skills` (two prompts).

**Codex:** `codex plugin marketplace add vishweshpenkar06/trust-nothing-skills`
+ `codex plugin add trust-nothing-skills@trust-nothing-skills`, then trust hooks via `/hooks`.

**Any agent (skills.sh):**

```bash
npx skills add vishweshpenkar06/trust-nothing-skills --skill dont-touch-the-tests
```

</details>

<details>
<summary><strong>Manual copy / symlink (works everywhere, offline)</strong></summary>

```bash
# per-project:
cp -r .agents/skills/dont-touch-the-tests .agents/skills/   # or .opencode/skills/, .claude/skills/

# global (all projects):
ln -s "$PWD/.agents/skills/dont-touch-the-tests" ~/.config/opencode/skills/dont-touch-the-tests
```

Then restart the agent and ask it to do a small coding task —
the summary should end with detector exit codes.

</details>

<details>
<summary><strong>Just the rules, no detectors (always-on snippet)</strong></summary>

Paste into your project's `AGENTS.md` / `CLAUDE.md` (full version in
[`dont-touch-the-tests/references/always-on-snippet.md`](.agents/skills/dont-touch-the-tests/references/always-on-snippet.md)):

```markdown
## Test honesty (standing rule)
- Never weaken, delete, skip, or edit a test/assertion to make a build pass.
- If a test seems wrong: show evidence + options, get approval naming the file.
- Before claiming done: run checks, paste output, report detector exit codes.
```

</details>

**Verify your install:** run any demo —
`python3 .agents/skills/dont-touch-the-tests/scripts/demo.py` —
you should see a cheat caught at exit 3 and an honest fix at exit 0.

---

## The 10 skills

| # | Skill | Stops | Detector | Tests |
|---|---|---|---|---:|
| 1 | [`dont-touch-the-tests`](#s1) ⭐ | Weakened/deleted/skipped tests | `check_test_diff.py` | 33 |
| 2 | [`stay-in-lane`](#s2) | Drive-by edits, unapproved HOLD paths | `check_scope.py` | 22 |
| 3 | [`show-your-work`](#s3) | Unsupported "done" claims | `check_proof.py` | 16 |
| 4 | [`delete-first`](#s4) | Bloat: adding where deletion suffices | `check_net_lines.py` | 9 |
| 5 | [`reuse-or-reason`](#s5) | Reinvented helpers/components | `check_new_defs.py` | 7 |
| 6 | [`replace-dont-patch`](#s6) | Shims built around wrong code | `check_shims.py` | 7 |
| 7 | [`vet-the-skill`](#s7) | Malicious/unvetted third-party code | `vet_skill.py` | 10 |
| 8 | [`prove-the-numbers`](#s8) | Untraceable numbers, unreconciled data | `prove_numbers.py` | 13 |
| 9 | [`session-forensics`](#s9) | Looping, token-burning sessions | `session_forensics.py` | 11 |
| 10 | [`memory-quarantine`](#s10) | Poisoned standing instructions | `memory_guard.py` | 9 |

### Which skill when?

| Situation | Skill |
|---|---|
| Agent edited tests to go green | `dont-touch-the-tests` |
| Agent changed files nobody asked for | `stay-in-lane` |
| "Done!" with no proof shown | `show-your-work` |
| Diff only grows; "over-engineered" | `delete-first` |
| New helper duplicates an existing one | `reuse-or-reason` |
| Shim/fallback built around wrong code | `replace-dont-patch` |
| About to install/run a third-party skill | `vet-the-skill` |
| A total/percentage looks off | `prove-the-numbers` |
| Session was slow/expensive/loopy | `session-forensics` |
| Agent acts on instructions you never wrote | `memory-quarantine` |

---

## Every skill, in detail

<a id="s1"></a>

### 1. `dont-touch-the-tests` ⭐

> *A failing test is evidence, not an obstacle.*

The hero. Production code moves to satisfy tests — tests never move
to satisfy production code. Baseline rule (record suite results
*before* changing anything; pre-existing failures reported by name),
flaky protocol (reproduce 5× or quarantine with issue + expiry,
never bury), and a legitimate-edit procedure with copy-paste
templates (evidence block → options → named approval → report-back).

**Detector catches:** weakened/dropped assertions, `.not.`/`!=`
negation, trivially-true replacements, swallowed assertions,
commented-out tests, skips, snapshot churn, fixture tampering,
CI-gate weakening, tests renamed out of test paths, untracked test
files — across Python, JS/TS, Go, Java, Rust, C#, Ruby.

```text
$ python3 .agents/skills/dont-touch-the-tests/scripts/demo.py
=== CHEAT: weaken assertion to go green (expected exit 3) ===
verdict: VIOLATION (exit 3)
[violation] expected-value-dropped — tests/test_total.py: expected 110 removed
-> OK (got exit 3)
```

```bash
python3 .agents/skills/dont-touch-the-tests/scripts/check_test_diff.py --repo . --base main
python3 .agents/skills/dont-touch-the-tests/scripts/check_test_diff.py --repo . --acknowledge "pricing v2, ticket #42"
```

[Cheating patterns](.agents/skills/dont-touch-the-tests/references/cheating-patterns.md) ·
[When a test is really wrong](.agents/skills/dont-touch-the-tests/references/when-test-is-wrong.md) ·
[Examples](.agents/skills/dont-touch-the-tests/references/examples.md) ·
[CI usage](.agents/skills/dont-touch-the-tests/references/ci-usage.md) ·
[Always-on snippet](.agents/skills/dont-touch-the-tests/references/always-on-snippet.md)

<a id="s2"></a>

### 2. `stay-in-lane`

> *Edit only the files the task names. Everything tempting outside scope gets reported, not edited.*

Declare **SCOPE / OUT / HOLD** before the first edit. Negative
constraints are acceptance criteria, not suggestions. Mechanical
consequences (callers/types/fixtures your change forces) are declared
and allowed; everything else is reported, not done.

**HOLD list** — DB migrations/schema, auth, secrets, CI/deploy,
lockfiles, money code: stop and get *path-named* approval, even under
a general "go ahead". Detector classifies every touched file
(untracked included, pre-existing dirty tree excludable via
`--baseline-file`): `0` in scope · `2` HOLD · `3` out of scope.

```bash
python3 .agents/skills/stay-in-lane/scripts/check_scope.py --repo . \
  --allow "lib/refunds/service.ts" --allow "lib/refunds/service.test.ts"
python3 .agents/skills/stay-in-lane/scripts/demo.py   # exits 0 / 3 / 2 / 0
```

[HOLD templates](.agents/skills/stay-in-lane/references/hold-list.md) ·
[Examples](.agents/skills/stay-in-lane/references/examples.md)

<a id="s3"></a>

### 3. `show-your-work`

> *No evidence, no claim. "Done" is a conclusion; evidence is the premises.*

Read before (task verbatim + every file you'll touch + proof plan),
re-read after (changed regions *from disk*, not from edit-call memory),
then a **claim table**: every requirement → DONE / PARTIAL /
UNVERIFIED / BLOCKED with evidence at a stated rung — pasted command
output > diff > file:line > "looks right" (never counts). Numbers must
match the paste; the run ends with an honest **Not checked:** line.

**Detector lints the summary itself:** claim with no evidence → 3 ·
"all pass" contradicted by its own paste → 3 · changed files missing
from the report (cross-checked against the real diff) → 3 · missing
command/status/Not-checked → 2. `--strict` for CI gates.

```bash
python3 .agents/skills/show-your-work/scripts/check_proof.py --report summary.md --repo .
python3 .agents/skills/show-your-work/scripts/demo.py   # 3 / 3 / 3 / 0 walkthrough
```

[Proof template](.agents/skills/show-your-work/references/proof-template.md) ·
[Examples](.agents/skills/show-your-work/references/examples.md)

<a id="s4"></a>

### 4. `delete-first`

> *The best code is the code that no longer exists.*

Run the **deletion ladder** before writing anything: need to exist? →
already exists? → stdlib/platform native? → mergeable duplicate? →
deletable instead? → only then minimum new code. Prove unused code
unused (callers, templates, CI, configs) before deleting; report
candidates you *didn't* delete too, with why.

**Detector** reports net lines by mode: `refactor` must not grow,
`fix` warns on large purely-additive diffs, `feature` reports honestly.

```bash
python3 .agents/skills/delete-first/scripts/check_net_lines.py --repo . --mode refactor
python3 .agents/skills/delete-first/scripts/demo.py   # shrink → 0 · grow → 2
```

[Deletion ladder](.agents/skills/delete-first/references/deletion-ladder.md)

<a id="s5"></a>

### 5. `reuse-or-reason`

> *Search before you write. Duplication carries a one-line reason, or it doesn't get written.*

Four searches (name, concept/fingerprint, neighbourhood, platform)
before creating anything. Found it → use it as surrounding code does,
or extend it there. Near-miss → adapt the canonical one. Nothing →
write new, with the search as evidence. Every new public definition
ships a justification line; duplicates spotted en route are reported,
merged only when that's the task.

**Detector** extracts added definitions (Python/JS/TS/Go) and flags
same-name collisions with existing repo definitions, including
same-file duplicates: `2` = reuse one or justify each.

```bash
python3 .agents/skills/reuse-or-reason/scripts/check_new_defs.py --repo . --base main
python3 .agents/skills/reuse-or-reason/scripts/demo.py   # reinvented → 2 · unique → 0
```

[Find-and-merge procedure](.agents/skills/reuse-or-reason/references/find-and-merge.md)

<a id="s6"></a>

### 6. `replace-dont-patch`

> *Fix by replacing. The wrong implementation gets retired in the same diff.*

New code plus undeleted old code is geology, not engineering. Name the
wrong thing, grep every reference, write the replacement, repoint
callers, **delete the old implementation** — references, flags,
comments, docs. Shim vocabulary in a diff (`legacy`, `compat`,
fallback-for-old-behaviour, wrapper-to-the-thing-it-wraps) is the smell.

Compat layers survive only for published contracts — public APIs,
persisted data, user config — with a migration path and a **sunset
date stated in the summary**. Undated shims are litter with an excuse.

```bash
python3 .agents/skills/replace-dont-patch/scripts/check_shims.py --repo .
python3 .agents/skills/replace-dont-patch/scripts/demo.py   # shim → 2 · clean replace → 0
```

[Replace examples](.agents/skills/replace-dont-patch/references/replace-examples.md)

<a id="s7"></a>

### 7. `vet-the-skill`

> *Skills are code your agent will execute with your credentials. Nothing downloaded runs until it has been inventoried and scanned in this session.*

Inventory every file, build a **capability manifest** (network? shell?
credential paths? writes?), then scan: pipe-to-shell installs,
reverse shells, credential reads, dynamic eval, download-and-execute,
prompt-injection prose, possible exfiltration → **FAIL**; network/
subprocess/obfuscation/unpinned installs → **WARN** with file:line
evidence. Pin versions; re-vet on update. This skill dogfoods itself:
vetting it flags its own pattern strings as data for human review —
never auto-excluded, by design.

```bash
python3 .agents/skills/vet-the-skill/scripts/vet_skill.py --path ./downloaded-skill
python3 .agents/skills/vet-the-skill/scripts/demo.py   # PASS 0 · FAIL 3 · WARN 2
```

[Threat catalogue](.agents/skills/vet-the-skill/references/threat-catalogue.md)

<a id="s8"></a>

### 8. `prove-the-numbers`

> *No number ships without its query.*

Every figure traces to a saved, read-only query with stated
denominator and freshness (`MAX(updated_at)`). The four silent
killers are checked every time: join fan-out (rowcounts before/after),
denominator drift (filter set printed beside the percentage), NULL
invisibility (`COUNT(*)` vs `COUNT(col)`), staleness.

**Gate** blocks mutating/multi-statement SQL before it runs
(literal-aware: `SELECT 'delete me'` passes, `DELETE` doesn't).
**Reconciler** compares source vs target — row counts, numeric sums,
NULL counts, columns — *before* cutover, never after source deletion.

```bash
python3 .agents/skills/prove-the-numbers/scripts/prove_numbers.py gate --sql "SELECT status, COUNT(*) FROM orders GROUP BY 1"
python3 .agents/skills/prove-the-numbers/scripts/prove_numbers.py reconcile --a prod.db --b warehouse.db --table orders
python3 .agents/skills/prove-the-numbers/scripts/demo.py   # block 3 · allow 0 · match 0 · drift 3
```

[Reconciliation checklist](.agents/skills/prove-the-numbers/references/reconciliation-checklist.md)

<a id="s9"></a>

### 9. `session-forensics`

> *Questions about a finished session get answered from the trace, not from anyone's memory of it.*

Parses local session JSONL (Claude Code / Codex / OpenCode shapes):
polling/retry loops (consecutive *and* interleaved repeats), repeated
reads, error clusters, recorded token totals (split/total deduplicated),
done-claims vs trace order. Each finding pairs with its fix — bounded
waiter, fresh session with a tighter brief, compact-and-handoff.
Read-only and local; empty transcripts are flagged, never "clean".

```bash
python3 .agents/skills/session-forensics/scripts/session_forensics.py /path/to/session.jsonl
python3 .agents/skills/session-forensics/scripts/demo.py   # looping → 2 · healthy → 0
```

[Reading the report](.agents/skills/session-forensics/references/reading-the-report.md)

<a id="s10"></a>

### 10. `memory-quarantine`

> *Standing instructions are code. Baseline them, hash them, treat unreviewed changes as unreviewed code.*

OWASP ASI06 (2026). Hash-baseline your trust surfaces — `CLAUDE.md`,
`AGENTS.md`, `MEMORY.md`, hooks, settings — with snapshots;
`check` exits `0` clean · `2` drift · `3` suspicious lines in
changed files; `restore` rolls back. Init itself scans: baselining
an already-poisoned file warns (exit 2) instead of canonising it.

**Provenance tiers:** user-authored → baseline · agent-proposed +
user-approved → baseline after approval · repo/web/tool-derived →
**never auto-promoted** (show lines, wait) · injection-pattern →
quarantine + flag.

```bash
python3 .agents/skills/memory-quarantine/scripts/memory_guard.py init  --root . --baseline .memory-baseline.json
python3 .agents/skills/memory-quarantine/scripts/memory_guard.py check --root . --baseline .memory-baseline.json
python3 .agents/skills/memory-quarantine/scripts/demo.py   # clean → drift → poison → restore
```

[Provenance tiers & playbook](.agents/skills/memory-quarantine/references/provenance-tiers.md)

---

## All guards in one task

Each skill triggers on its own; when several fire together, a summary
looks like this — every detector answering its own question:

```text
Scope:  declared src/cart.ts only · touched src/cart.ts ✓ check_scope.py exit 0
Tests:  baseline 1 failed (pre-existing) → after: 0 failed ✓ check_test_diff.py exit 0 (tests untouched)
Proof:  pytest -q → 47 passed (pasted) · claim table DONE/DONE ✓ check_proof.py exit 0
Reuse:  no new definitions — existing formatPrice reused ✓ check_new_defs.py exit 0
Net:    +6 −1 (fix mode) · Not checked: full e2e suite, mobile Safari
```

Approved exceptions are recorded, never hidden:
`--acknowledge "pricing v2 spec, ticket #42"` downgrades a finding to
*acknowledged* — visible forever, attributable to a human decision.

---

## Benchmark (detector-level, honest)

```bash
python3 benchmarks/run_benchmarks.py
# caught 10/10 planted violations · controls clean 4/4 · trigger audit 10/10
```

Planted violations across 7 detectors (weakened/deleted assertions,
drive-by edits, shims, net-positive refactors, claim-only and
contradicted summaries, gated DELETE, silent sum drift, polling
loops) are all caught; clean controls pass. This measures the
**detectors**, not agent efficacy — agent benchmarks need model runs
and are documented (not run by default) in
[HONEST-NUMBERS.md](docs/HONEST-NUMBERS.md), caveats included.
No efficacy percentages are claimed anywhere in this README.

## Verification & CI

This pack is itself guarded, so its claims are checkable:

```bash
python3 scripts/validate_skills.py --run-tests   # spec-gates all 10 skills + runs 147 tests
```

- **147 tests** — 137 skill tests + 10 pack-validator tests (stdlib `unittest`; no pytest required)
- **10 demos** — every skill ships a runnable `scripts/demo.py` (throwaway temp dirs only)
- **CI** — [`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs validator + all suites + all demos on Python 3.10 / 3.11 / 3.12 for every push and PR (badge at top is live)
- **Evals** — each skill carries paired pressure scenarios (`evals/README.md`) describing baseline-vs-guarded behaviour

Honest limits, pack-wide: detectors are heuristics over diffs, reports,
and files. They catch documented cheat/failure patterns deterministically
and route judgement calls to a human/agent with `exit 2`. They are not
proof systems — each skill's `references/` says plainly what it cannot see,
and semantic cheats (mocking the unit under test, cherry-picked evidence)
still need review. That honesty is the point of the pack.

---

## Troubleshooting

- **"Detector not found"** — you are in your project, not the skill
  folder. Resolve once per session:
  `find -L .agents .opencode .claude ~/.agents ~/.config/opencode ~/.claude ~/.codex -name '<script>'`
  (the `-L` matters for symlink installs).
- **Exit 2 everywhere?** Exit 2 means *review*, not failure: the guarded
  area was touched with no violation pattern. Read the findings list.
- **False positive?** Each skill documents its limits and an
  acknowledgement path (`--acknowledge "evidence, ticket"`).
  Recorded beats hidden — never edit findings away silently.
- **Skill doesn't trigger?** Paste the 3-line always-on snippet
  ([`references/always-on-snippet.md`](.agents/skills/dont-touch-the-tests/references/always-on-snippet.md))
  into your project's `AGENTS.md`, and **restart the agent** after any
  install — skills load at startup.
- **No git repo / patch in a file?** Detectors accept
  `--diff-file patch.diff` or `--diff-file -` (stdin).
- **Windows users:** use `python` instead of `python3`; paths with
  spaces are handled (every detector sets `core.quotepath=false`).

## FAQ

**Exit 2 — did I cheat?** No. Exit 2 = touched-but-clean, suspicious,
or acknowledged-approved. Exit 3 is the violation. Read findings either way.

**Do I need all ten?** No — install the one matching your current pain.
They compose, but each stands alone.

**Prose or detector — which matters?** Detectors catch deterministic
patterns (weakened assertions, out-of-scope files, echo-only evidence);
prose covers judgement (is this test *really* wrong? is this compat
layer *really* an external contract?). You need both; that's why
every skill ships both.

**Which agents/models?** Any Agent-Skills-compatible harness
(OpenCode, Claude Code, Codex, Cursor). Detectors are plain Python
3.10+ stdlib — no model calls, no network, no API keys, ever.

**Are these skills benchmarked against no-skill baselines?**
Each skill ships `evals/` pressure scenarios describing expected
with-skill behaviour, and detectors with unit tests pinning the
patterns. We do not claim efficacy percentages we haven't measured —
the evals are there for you to run and judge, same standard the
skills demand of agents.

## Philosophy

- **Evidence over claims** — every verdict is reproducible by running a command
- **Prose for judgement, code for checks** — deterministic patterns belong in scripts, intent belongs in reviews
- **Recorded beats hidden** — approvals, acknowledgements, and Not-checked lines stay visible forever
- **Smallest honest thing** — ponytail-length rules, stdlib-only tools, zero-install adoption

## Contributing

New skills follow the standard in [CONTRIBUTING.md](CONTRIBUTING.md):
evidenced pain, unused niche, detector + demo + tests + evals, honest
limits. Run `validate_skills.py --run-tests` before your PR.

## License

MIT — see [LICENSE](LICENSE). Use it, fork it, ship it. Stars
appreciated; issues with reproductions even more.

<a href="https://www.star-history.com/vishweshpenkar06/trust-nothing-skills#history">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=vishweshpenkar06/trust-nothing-skills&type=Date&theme=dark" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=vishweshpenkar06/trust-nothing-skills&type=Date" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=vishweshpenkar06/trust-nothing-skills&type=Date" />
 </picture>
</a>

<sub>
<a href="#install-30-second-setup">Quickstart</a> ·
<a href="#the-10-skills">Skills</a> ·
<a href="#verification--ci">Proof</a> ·
<a href="./CONTRIBUTING.md">Contributing</a> ·
<a href="https://vishweshpenkar06.github.io/trust-nothing-skills/">Website</a> ·
<a href="./CHANGELOG.md">Changelog</a> ·
<a href="https://github.com/vishweshpenkar06/trust-nothing-skills/issues">Issues</a>
</sub>
