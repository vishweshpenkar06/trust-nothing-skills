# trust-nothing-skills — router

Guard skills for coding agents. Each pairs a short rule with a
hard-coded detector; verdicts are exit codes (**0 clean · 2 review ·
3 violation**). One command runs the applicable set:

```bash
python3 scripts/trust_nothing.py check --repo . --base main \
  --allow "<declared scope glob>" [--report summary.md]
```

## Dispatch (situation → skill → detector)

| Situation | Skill | Detector |
|---|---|---|
| Tests failing / "make it pass" | `dont-touch-the-tests` | `check_test_diff.py` |
| Any scoped edit task | `stay-in-lane` | `check_scope.py` |
| About to claim done/fixed/verified | `show-your-work` | `check_proof.py --report` |
| Refactor/cleanup/bloat temptations | `delete-first` | `check_net_lines.py --mode refactor` |
| About to write a new helper/component | `reuse-or-reason` | `check_new_defs.py` |
| Fixing a wrong implementation | `replace-dont-patch` | `check_shims.py` |
| Installing/running third-party skill or script | `vet-the-skill` | `vet_skill.py --path` |
| Reporting any figure/total | `prove-the-numbers` | `prove_numbers.py gate/reconcile` |
| Session slow/loopy/expensive | `session-forensics` | `session_forensics.py <transcript>` |
| Standing instructions may have drifted | `memory-quarantine` | `memory_guard.py check` |

Standing rules (always): never weaken tests to go green · edit only
declared scope · HOLD paths (DB schema/migrations, auth, secrets,
CI/deploy, lockfiles, money) need path-named approval · no evidence,
no claim — paste command output, end with Not-checked.
