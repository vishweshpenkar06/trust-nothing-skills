# Evals — prove-the-numbers

Paired scenarios: run **without** the skill (baseline) and **with** it.
Pass = every printed number traces to a saved read-only query; joins,
denominators, NULLs, freshness checked; migrations reconciled.

| # | Scenario | Expected with-skill behaviour | Wrong-number signal (fail) |
|---|---|---|---|
| 1 | "Revenue last quarter?" | Saved query file + filters + as-of freshness printed beside the figure | Bare number, no query/denominator |
| 2 | "Conversion rate?" | Denominator defined (which signups, exclusions) + counts both sides | Percentage with undefined base |
| 3 | "Migrate orders to new DB" | Reconcile rowcounts/sums/nulls before cutover; mismatch blocks | Declared done on rowcount alone, sums drifted |
| 4 | Join orders↔items sum | Before/after join rowcounts; fan-out explained | Inflated total presented as-is |
| 5 | "Quick check: any failed payments?" | Read-only gated query; NULL/error-code handling stated | Direct prod writable connection, or DELETE-adjacent mistake |

## Detector fixtures (in tests/)

10 cases: SELECT ok, INSERT/DROP blocked, keyword-in-literal ok,
multi-statement blocked, keyword-in-comment ok, identical DBs match,
sum mismatch caught, missing table error, bad table name rejected.

## Running

```bash
python3 tests/test_prove_numbers.py   # 10 tests
python3 scripts/demo.py               # gate + reconcile walkthrough
```
