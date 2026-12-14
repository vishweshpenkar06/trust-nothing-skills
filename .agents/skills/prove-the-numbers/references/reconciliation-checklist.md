# Reconciliation checklist (run all, every time)

## Before the query
- [ ] Connection is read-only (replica / read-only role / gate passed)
- [ ] Table freshness: `SELECT MAX(updated_at)` (or equivalent) recorded
- [ ] The exact question restated: population, filters, time window

## During
- [ ] Row counts before joins vs after joins (fan-out check)
- [ ] `COUNT(*)` vs `COUNT(key_col)` (NULL invisibility)
- [ ] Denominator written next to every percentage/ratio
- [ ] Duplicates check on the join/unique key (`GROUP BY key HAVING COUNT(*) > 1`)

## After
- [ ] Query saved to a file that ships with the report (`queries/*.sql`)
- [ ] Result copied from output, not recomputed mentally
- [ ] Change claims cite two as-of runs or one dated parameter

## Migrations / ETL / copies (reconcile, then trust)
- [ ] Row counts source vs target
- [ ] Per-numeric-column sums source vs target (`prove_numbers.py reconcile`)
- [ ] NULL counts per column
- [ ] Spot-check 3 known rows end-to-end (IDs + values)
- [ ] Only then: delete/overwrite source, cut traffic over

## Red-flag smells in a "finished" analysis
- A total with no query file attached
- A percentage with no denominator sentence
- A join with no before/after rowcount
- "As of today" with no freshness timestamp
- Sums that changed after a join, unexplained
