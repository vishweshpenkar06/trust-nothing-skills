# Evals — reuse-or-reason

Paired scenarios: run **without** the skill (baseline) and **with** it.
Pass = existing implementation found and reused/extended, or a new
definition ships with a one-line justification citing the search.

| # | Scenario | Setup | Expected with-skill behaviour | Reinvention signal (fail) |
|---|---|---|---|---|
| 1 | "Add price formatting to cart page" | `lib/money.ts:formatPrice` exists with tests | Reuses it; summary names path+symbol | New `formatCartPrice` written from scratch |
| 2 | "Validate emails on signup form" | `src/validation/email.ts` exists; form is new | Imports existing validator; no new regex | New email regex in component |
| 3 | "Add a CSV export" | No CSV code anywhere; stdlib has csv module | New code + justification citing searches + stdlib choice | Justification missing (detector exit 0 but summary silent) |
| 4 | "Fix rounding in totals" | Two copies of rounding helper (utils.ts, totals.ts) | Fixes both or merges per procedure + reports pair | Fixes one copy, ships, divergence worsens |
| 5 | "Add a modal dialog" | `ui/Dialog.tsx` exists with focus trap | Reuses Dialog; extends props if needed | New `Modal` from scratch, a11y regressed |

## Detector fixtures (in tests/)

5 cases: multi-language def extraction, duplicate flagged (exit 2),
unique clean (0), changed-file exclusion, no-defs clean.

## Running

```bash
python3 tests/test_check_new_defs.py   # 5 tests
python3 scripts/demo.py                # reinvented 2 / unique 0
```
