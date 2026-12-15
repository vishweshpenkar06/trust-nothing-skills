# Changelog

All notable changes to `dont-touch-the-tests` (and later skills in this
pack). Format: [Keep a Changelog](https://keepachangelog.com/). Versions
follow the skill's `metadata.version`.

## Phase 7 — final audit & release

- Validator 1.3.0: pack-level checks (manifest/hook JSON validity,
  marketplace↔plugin name alignment, skill paths exist, README link
  integrity) — broken manifests or dead links now fail validation
- Plugin manifests bumped to 1.1.0; tagged release v1.1.0
- Final totals: 137 skill tests + 10 validator tests = 147, all green

## Phase 6 — README v-max

- Benchmark section with real Phase-4 results + caveats, linking
  docs/HONEST-NUMBERS.md (no efficacy claims made)
- Plugin install routes (Claude marketplace two prompts, Codex) at
  the top of Install; website link in hero nav and footer
- Auto-wiring (hooks) described in How it works

## Phase 5 — website (zero-build, GitHub Pages)

- `scripts/build_site.py` generates the whole site from SKILL.md
  frontmatter (single source of truth, never hand-duplicated):
  landing page + 10 per-skill pages + hero.svg verdict graphic
- Design per taste/impeccable/hallmark synthesis from the user's
  downloaded libraries: antithesis headline, literal install command
  in hero with copy button, real terminal output as demo, one
  ground/ink/accent with verdict colors reserved for exit semantics,
  no gradients/eyebrows/fake dashboards, reduced-motion support
- Verified by Playwright screenshots at 1440px and 390px (no overflow,
  no console errors after inline SVG favicon)
- `.github/workflows/pages.yml` deploys docs/ on push

## Phase 4 — benchmark harness + honest numbers

- `benchmarks/run_benchmarks.py`: 10 planted violations + 4 clean
  controls across 7 detectors, plus static trigger audit (10 skills)
- Results: 10/10 caught, 4/4 controls clean, trigger audit 10/10 —
  published with full caveats in `docs/HONEST-NUMBERS.md`
  (detector-level measurement; agent-efficacy design documented,
  not run by default — no invented percentages)
- Benchmark wired into CI

## Phase 3 — hooks auto-wiring

- Claude hooks (`hooks/hooks.json`, wired in plugin.json): SessionStart
  router injection (survives compaction) + PreToolUse Edit/Write guard
  (`hooks/guard_edit.py`): denies assertion-stripping test edits and
  unapproved HOLD paths, fail-open everywhere, TRUST_NOTHING_DISABLE opt-out
- OpenCode plugin (`.opencode/plugins/trust-nothing.mjs`, dual-shape,
  node-checked) mirroring the same guard; Cursor always-apply rule
- `tests/test_hooks.py`: 7 tests incl. garbage-input fail-open proof

## Phase 2 — native distribution

- Claude plugin + marketplace manifests (source "./", all 10 skills
  explicitly listed), Codex plugin manifest + marketplace, root
  AGENTS.md router, INSTALL.md single install source, canonical
  install-block, skills.sh.json groupings (Guardrails/Proof/
  Simplicity/Trust & Safety)
- FIX (caught by live `npx skills add --list`): Phase-0 trigger
  appends broke YAML frontmatter in 3 skills — skills.sh skipped
  them entirely. Sentences moved inside description blocks; local
  YAML + remote installer re-verified (Found 10)

## Phase 1 — unified CLI + installer

- `scripts/trust_nothing.py`: `check` (all applicable detectors, one
  verdict), `doctor` (pack self-audit), `list`; 4 unit tests
- `./setup`: per-host symlink/copy installer (claude/codex/cursor/
  opencode, global/project, --dry-run/--force/--uninstall), never
  overwrites foreign dirs without --force, prints every path

## Phase 0 — truth sweep

- Fixed dead README anchors, `itemmdash;` corruption, stale eval
  test-counts (regenerated from actual suites), CHANGELOG ordering
- Cited external stats (arXiv/Snyk/OWASP links) per README's own promise
- CI now runs ALL 10 demos (loop) + validator tests — steps fixed to
  match what README claims
- Detector find-paths now include ~/.claude and ~/.codex; missing
  invocation added to replace-dont-patch; trigger de-overlap language
  across stay-in-lane / show-your-work / reuse-or-reason

## Polish round 3 — final audit

- All 10 skill demos re-run green; pack secret-scan clean
- No stale planned markers; test totals verified (114 skill + 7
  validator = 121); pack stats line in README
- Full CI (validate + all suites + all demos, Python 3.10–3.12) green

## Polish round 2 — docs & help

- README: "Which skill when" map (10 situations), combined-guards
  summary example, pack-wide troubleshooting
- CONTRIBUTING.md: how to add a skill to the pack to standard
- Test counts corrected after round 1 (memory 7, forensics 7, vet 8)

## README rebuilt to full pack showcase

- Every skill now has an equal-depth section: tagline, rule summary,
  detector command, real demo output, reference links (skills 4–10
  previously had none)
- Added: badges + stats line, contents nav, why-this-pack evidence,
  how-it-works anatomy + pack-wide exit-code table, combined-guards
  example, verification/CI section, expanded troubleshooting + FAQ
- Removed stale rows/counts; all 29 relative links verified present

## 400% polish round — one hardening per skill + completeness gate

- dont-touch-the-tests 1.6.0: conftest/fixture-config changes flagged
- stay-in-lane 1.3.0: `--ignore` globs for noise paths
- show-your-work 1.3.0: placeholder evidence (TODO/<command>) flagged
- delete-first 1.1.0: `--fail-on-positive` CI gate (refactor net>0 → exit 3)
- reuse-or-reason 1.2.0: same-file duplicates flagged; `--report`
  justifications acknowledged by name
- replace-dont-patch 1.2.0: v1-adapter / old-kept patterns
- vet-the-skill 1.2.0: pre/postinstall hooks FAIL; download-and-execute warned
- prove-the-numbers 1.2.0: EXPLAIN ANALYZE warns; `--pk` key-set reconciliation;
  relative float tolerance
- session-forensics 1.2.0: interleaved repeats ≥5 flagged; total_tokens
  preferred over splits; oversized-session finding; empty transcript flagged
- memory-quarantine 1.2.0: init-time poison scan warns; `list` subcommand;
  empty baseline flagged
- Pack validator 1.2.0: **completeness gate** — every skill must ship
  demo.py + tests + evals + references or validation fails.
- Tests: 137 skill + 9 validator = 146, all green

## README rebuilt from top-repo patterns

- Studied ponytail / mattpocock / superpowers / caveman / gstack READMEs
  live and applied their shared structure: centered hero + tagline,
  badge row, stat cards with honest sourced numbers, failure-mode
  story section, before/after comparison, how-it-works loop diagram,
  per-harness install in collapsibles, per-skill deep dives with real
  demo output, philosophy, star-history chart
- All 10 skills now showcased equally (previously only 1–3 had sections);
  explicit anchor ids per skill; all relative links verified

## Max polish round — cross-cutting hardening

- All git detectors: `-c core.quotepath=false` — filenames with spaces
  and non-ASCII now classify correctly (proven live, src/my file.py)
- Pack validator 1.1.0: compile-checks every shipped .py file
  (syntax errors fail validation, with regression test)
- show-your-work 1.2.1: evidence window = next 5 non-empty lines
  (blank separators no longer hide real output)
- session-forensics 1.1.1: total_tokens=0 falls back to split fields
- reuse-or-reason 1.1.1: repo scan skips venv/.venv/__pycache__
- Patch version bumps: dont-touch-the-tests 1.5.1, stay-in-lane 1.2.1,
  delete-first 1.0.1, replace-dont-patch 1.1.1
- Tests: 126 skill + 8 validator = 134, all green

## Ultra polish — all skills (detector round)

- dont-touch-the-tests 1.5.0: test-file renames out of test paths flagged;
  `.not.`/`!=` negation weakening flagged; untracked tests + production
  assertion removals (1.4.0)
- stay-in-lane 1.2.0: `*auth*` glob anchored (author.py false-positive fix)
- show-your-work 1.2.0: boundary-aware basename matching (a.py ≠ data.py)
- reuse-or-reason 1.1.0: same-file duplicate definitions flagged
- replace-dont-patch 1.1.0: old-implementation/temp-workaround/adapter patterns
- vet-the-skill 1.1.0: download-and-execute pattern; nothing-scanned warns
- prove-the-numbers 1.1.0: SELECT…INTO blocked; float-sum tolerance relative
- session-forensics 1.1.0: repeated commands ≥5 flagged even when interleaved;
  total_tokens preferred over split fields; empty transcript flagged
- memory-quarantine 1.1.0: init scans for already-poisoned files (exit 2);
  empty baseline flagged
- Tests: 124 skill + 7 validator = 131, all green; all 10 demos pass

## Polish round 1 — detector hardening (all skills)

- session-forensics: empty/unparseable transcript now EMPTY-TRANSCRIPT
  exit 2 instead of a misleading clean pass
- vet-the-skill: directory with nothing scannable warns instead of PASS
- memory-quarantine: zero-file baseline flagged EMPTY-BASELINE exit 2
- Tests: forensics 6→7, vet 7→8, memory 6→7; pack validator ALL PASS

## memory-quarantine — [1.0.0]

### Added
- Trust-surface hygiene (OWASP ASI06): hash-baseline CLAUDE.md/AGENTS.md/
  MEMORY.md/hooks/settings, drift + suspicious-line detection,
  snapshot/restore, provenance tiers (T1 user → T4 injection never promoted)
- `scripts/memory_guard.py` init/check/restore; 6 unit tests; demo
  (clean/drift/poison/restore); incident playbook; 4 eval scenarios

## session-forensics — [1.0.0]

### Added
- Transcript-first diagnostics: answer session questions from the JSONL
  trace, not memory; loop/repeat/error/token/claim signals with matched fixes
- `scripts/session_forensics.py`: format-tolerant walker (tool calls,
  commands, repeated reads, error events, token totals with usage-dedup,
  done-claims, consecutive-repeat loop detection); 6 unit tests; demo;
  report-reading guide; 4 eval scenarios

## prove-the-numbers — [1.0.0]

### Added
- Number-provenance skill: every figure traces to a saved read-only
  query; join fan-out, denominator, NULL and staleness checks;
  source-vs-target reconciliation before cutover
- `scripts/prove_numbers.py`: SQL gate (mutating/multi-statement blocked,
  literal-aware) + sqlite reconciler (row counts, numeric sums, null
  counts, columns); 10 unit tests; demo; checklist; 5 evals

## vet-the-skill — [1.0.0]

### Added
- Pre-install supply-chain auditor: capability manifest + static scan
  (pipe-to-shell, reverse shells, credential reads, dynamic eval,
   prompt injection, exfiltration; network/subprocess/blob warns) with
  PASS/WARN/FAIL file:line verdicts; 7 unit tests + demo
- Threat catalogue incl. honest limits and self-scan behaviour
  (pattern strings in the scanner/fixtures flag as data — reviewed in
  context, never auto-excluded); 5 eval scenarios

## replace-dont-patch — [1.0.0]

### Added
- Replace-and-retire procedure: name the wrong implementation, repoint
  every caller, delete the old code in the same diff; compat only for
  published contracts with migration path + sunset date
- `scripts/check_shims.py` heuristic detector (5 tests), demo
  (shim flagged / clean replace passes), worked examples, 5 evals

## reuse-or-reason — [1.0.0]

### Added
- Search-before-write skill: name/concept/neighbour/platform search,
  canonical-copy procedure, mandatory one-line justification per new
  public definition
- `scripts/check_new_defs.py`: extracts added definitions (Py/JS/TS/Go)
  and flags same-name collisions with existing repo definitions;
  5 unit tests; demo (reinvented flagged exit 2, unique exit 0); 5 evals

## delete-first — [1.0.0]

### Added
- Subtraction-first skill: 6-rung deletion ladder (exist? exists already?
  stdlib/native? mergeable? deletable instead?) run before any addition
- `scripts/check_net_lines.py`: net added/removed by mode
  (refactor must not grow; fix warns on large purely-additive diffs);
  8 unit tests; demo (shrink exits 0, grow exits 2); 5 eval scenarios

## show-your-work — [1.1.0]

### Fixed
- Echoed command with no output after it no longer counts as evidence
  (unfenced and fenced paths tightened; "Files changed:" lines excluded
  from the output window)
- Extensionless files (Dockerfile, Makefile) now match the changed-files
  cross-check via substring matching
- "how it works" explanations no longer trigger completion-claim violations

### Added
- `--strict` mode: warnings become violations (exit 3) for CI gates
- Proportionality rule, UI/screenshot evidence standard, and
  anti-cherry-picking rule in SKILL.md; demo scenario 4 (echo-only)

## show-your-work — [1.0.0]

### Added
- Proof-before-done skill: read-before/re-read-after discipline, evidence
  ladder, DONE/PARTIAL/UNVERIFIED/BLOCKED claim table, baseline numbers rule
- `scripts/check_proof.py` summary linter: claim-without-evidence,
  contradicted-claim, files-not-reported (cross-checked vs real diff),
  missing command/status/not-checked warnings; unfenced-evidence support;
  report-file self-exclusion; 9 unit tests
- `references/proof-template.md`, `references/examples.md` (good vs bad
  summaries), `scripts/demo.py`, 5 eval scenarios; CI now runs its demo

## pack — validator + CI

### Added
- `scripts/validate_skills.py`: spec gate for every skill (name/folder,
  description length, <500 lines, referenced paths exist, LICENSE) with
  `--run-tests` executing each skill's suite; 6 unit tests
- `.github/workflows/ci.yml`: validate + run all tests + both demos on
  Python 3.10–3.12 for every push/PR

## stay-in-lane — [1.2.0]

### Fixed
- `*auth*` high-risk glob false-positived on `author.py` /
  `authors/` — patterns now anchored (`*auth.py`, `*_auth*`, `auth_*`, …)
  with regression tests

## dont-touch-the-tests — [1.4.0]

### Added
- Untracked new test files surface in the report (invisible to git diff)
- Assertions removed from production (non-test) code flagged suspicious
- Verdict REVIEW (exit 2) when findings exist but no test files touched

## stay-in-lane — [1.1.0]

### Added
- Untracked new files included in git mode (were invisible to `git diff`)
- `--baseline-file` (exclude pre-existing dirty-tree changes),
  `--acknowledge` (record named HOLD approval; downgrades HOLD to
  acknowledged exit 0, never excuses out-of-scope), `--scope-file`,
  `--no-untracked`
- Wider high-risk patterns: `.aws/`, `.ssh/`, `credentials.json`,
  tfstate, `*auth*`/`*login*`/`*oauth*`/`*middleware*`, `.envrc`
- `scripts/demo.py` 4-scenario newcomer demo; dirty-tree baseline rule,
  sub-agent scope-passing, and user-pressure widening procedure in SKILL.md
- Header-spoof resistance in diff parsing (content `---` lines ignored)

### Fixed
- Renames/deletions in `--diff-file` mode could double-count paths

## stay-in-lane — [1.0.0]

### Added
- Scope-guard skill: mandatory SCOPE/OUT/HOLD declaration before editing,
  negative constraints as acceptance criteria, HOLD list (DB migrations,
  auth, secrets, CI/deploy, lockfiles, money) requiring path-named approval
- `scripts/check_scope.py` classifier: exit 0 in-scope / 2 HOLD-review /
  3 out-of-scope; fnmatch allow/deny globs, built-in high-risk patterns,
  `--diff-file`/stdin support; 13 unit tests
- `references/hold-list.md` (templates), `references/examples.md`
  (4 worked scenarios), `evals/README.md` (5 pressure scenarios)

## dont-touch-the-tests — [1.3.0]

### Added
- Detector: commented-out test definitions, `pytest.skip()` calls,
  Go `t.Skip()`, Python `self.skipTest()` patterns; `--version` flag
- `scripts/demo.py`: 60-second newcomer demo (throwaway git repo,
  cheat caught at exit 3 vs honest fix at exit 0)
- `references/always-on-snippet.md`: 3-line standing rule for
  `AGENTS.md` when skill triggering is unreliable

### Fixed
- **Script path bug:** SKILL.md instructed `scripts/check_test_diff.py`
  relative to cwd, but agents run in the user's project root — the
  command failed in real use. Now resolves via `find` into `$DETECTOR`
  (also fixed the exit-3 remediation block the same way)

## [1.2.0]

### Added
- Multi-language detector coverage: Go (`t.Errorf`, testify, `func Test…`),
  Java/JUnit (`@Disabled`), Rust (`#[ignore]`, `#[test]`), C# (`[Ignore]`),
  Ruby/minitest (`assert_equal`)
- `--acknowledge "reason"` flag: human-approved test edits downgrade from
  violation to acknowledged findings — kept on record, exit 2
- `--diff-file -` reads patches from stdin
- `references/examples.md`: four worked transcripts (trap, approved
  refactor, user pressure, flaky test)
- `references/ci-usage.md`: GitHub Actions integration + exit-2/3 policy
- `SKILL.md` section: what to do when the *user* orders a test cheat
- LICENSE (MIT) and this changelog

### Fixed
- Exact→exact expectation changes (e.g. `110 → 100`) correctly classify
  as review (exit 2), not violation — found by the new test suite

## dont-touch-the-tests — [1.1.0]

### Added
- Detector: CI/test-runner gate weakening (`continue-on-error`, `--ignore`,
  `--deselect`), snapshot-modified, commented-out assertions, swallowed
  assertions, fixture-data changes, timeout-raise masking
- Pure test-file renames recognised (touched, not violation)
- SKILL.md: Step 0 baseline rule, flaky-test protocol, exit-3 remediation
  commands; evals expanded to 8 scenarios; patterns catalogue to 17

### Fixed
- Deleted test files were missed when `+++ /dev/null` had no preceding
  entry (parser now sources the path from the `---` line)
- Header lines inside hunks could be misparsed as file headers

## dont-touch-the-tests — [1.0.0]

### Added
- Initial skill: iron law, 5-step loop, forbidden-moves catalogue,
  when-test-is-wrong procedure, `check_test_diff.py` detector
  (assertions removed/weakened, tests deleted/skipped, trivially-true),
  11 unit tests, 5 eval scenarios
