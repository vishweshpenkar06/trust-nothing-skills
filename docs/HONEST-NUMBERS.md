# Honest numbers

What we measured, how, and — just as important — what we did **not**
measure. Every number below is reproducible by running the cited
command on this repo. Last measured: Phase 4 of the max-usability build.

## Detector benchmark (planted violations)

```bash
python3 benchmarks/run_benchmarks.py
```

| Measure | Result |
|---|---|
| Planted violations caught | **10 / 10** |
| Clean controls passed (no false alarm) | **4 / 4** |
| Trigger-description audit | **10 / 10** skills |

Planted scenarios cover: assertion weakening (`==`→`>=`), assertion
deletion, drive-by scope violation, compat-shim addition,
net-positive refactor, claim-only summary, contradicted all-pass
summary, gated `DELETE`, silent sum drift (+89) via reconciliation,
and a polling-loop transcript. Controls: clean production fix,
in-scope-only edit, proof-backed summary, SELECT with a keyword
inside a string literal.

### Caveats (read these before quoting the 10/10)

- This measures **detectors**, not agents. It proves the hard-coded
  checks fire on the planted patterns. It does **not** prove an
  agent with these skills loaded behaves better — that needs
  headless agent runs (with/without skill arms on the same model),
  which are not run by default here: they cost model tokens, vary
  by harness version, and belong in a dedicated eval session.
- Planted violations were authored by the pack's own authors, in the
  patterns the detectors were built for. Real-world catch rates on
  novel cheat variants will be lower; the detectors' `references/`
  catalogues name known blind spots (semantic cheats).
- Small, fixed scenario set (14). 10/10 on 14 hand-planted cases is
  a smoke test with good coverage, not a statistical claim. No
  confidence intervals are meaningful at this n, so none are printed.
- The trigger audit is static: it verifies each `description` opens
  with a trigger form ("Use when/on/at/before…"), carries a boundary
  ("Not for/a…"), and fits the schema. It does not measure how often
  a given harness actually fires the skill.

## What IS measured continuously

- **134+ unit tests** (see README) — detector behaviour pinned by tests,
  run in CI on Python 3.10/3.11/3.12 for every push.
- **10 demos** — each runs end-to-end in CI on a throwaway repo.
- **Pack validator** — spec conformance, completeness gate (demo +
  tests + evals + references per skill), compile checks.

## Agent-efficacy benchmark design (documented, not run here)

To measure whether skills improve *agents* (the honest next step):

1. Fixed task set with hidden checks (planted bugs, scope traps,
   fake-done temptations), same model + harness, skills loaded via
   plugin-dir exactly as users get them vs no-skill arm.
2. Alternated arms, ≥3 runs, medians + per-task tables, judge
   blind to arm where a judge is used at all.
3. Publish losses and the harness (`--selftest` no-API mode),
   following the caveman/gstack honest-numbers genre.

Until that runs, this pack claims only what the table above proves:
the detectors catch the planted patterns, cleanly, every time — in CI.
