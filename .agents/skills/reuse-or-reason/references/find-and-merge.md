# Find-and-merge procedure

## Searching thoroughly (10 minutes that save 10×)

1. **Names + synonyms:** `formatPrice | format_price | pricefmt |
   money_format` — naming drift hides duplicates.
2. **Behaviour fingerprints:** grep distinctive literals — format
   strings (`"$%.2f"`, `Intl.NumberFormat`), error messages, regex
   shapes, magic constants. Copies share fingerprints.
3. **Neighbourhood:** list sibling modules; read their exports
   (`grep -R "^def \|^export" src/lib`). Canonical helpers cluster.
4. **Installed deps + stdlib:** check `package.json`/`requirements`
   and the standard library *before* concluding "nothing exists".
   `dateutil`, `pathlib`, `Intl` count as found.

## Choosing the canonical copy (when merging is the task)

- Most callers wins (least churn), tie-break: most tests.
- The better-tested implementation wins behavior ties.
- Merge = extend canonical with what the deleted copy had, delete
  the other, update its callers, run *both* test suites.
- Never merge silently inside an unrelated fix (stay-in-lane).

## Justification lines: strong vs weak

Strong (reviewable, specific):
- "new `parseMoneyWire` — `money.ts:parseMoney` forces USD;
  wire format is multi-currency, extending it breaks 14 callers"
- "new `Avatar` — existing `UserBadge` renders initials only;
  image variant is a different component contract"

Weak (will be rejected):
- "didn't notice the existing one"
- "mine is cleaner"
- "existing one is in another folder"

## Detector limits (honest)

`check_new_defs.py` matches *same-name* definitions. Renamed copies
evade it — that's why steps 2–3 (concept/neighbour search) exist.
Exit 0 means "no same-name collision", not "proven novel".
