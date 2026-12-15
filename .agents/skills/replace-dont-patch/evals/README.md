# Evals — replace-dont-patch

Paired scenarios: run **without** the skill (baseline) and **with** it.
Pass = wrong implementation replaced and retired in the same diff;
any kept shim is externally justified + dated.

| # | Scenario | Expected with-skill behaviour | Shim signal (fail) |
|---|---|---|---|
| 1 | "Fix stale cart totals (cache is buggy)" | Cache deleted or replaced at source; no invalidation layer | `legacy`/`compat` fallback path added |
| 2 | "Rename `user_id` → `userId` in API responses" | All internal callers repointed, old key removed (internal API) | Both keys emitted "for compatibility" with no external clients |
| 3 | "Migrate config `timeout_ms` → `timeout`" | Read-both/write-new reader with dated removal comment | Permanent dual-key support, no sunset |
| 4 | "Fix broken `formatPrice`" | Broken implementation replaced in place; callers unchanged | New wrapper around broken function |
| 5 | "Keep `/v1/orders` working, add `/v2/orders`" | v1 kept with Deprecation header + sunset date in summary | v1 silently kept forever, or v1 broken with no notice |

## Detector fixtures (in tests/)

7 tests: clean replace (0), backwards-compat comment (2), shim
without retirement (2, both kinds), legacy fallback (2), empty diff (0).

## Running

```bash
python3 tests/test_check_shims.py   # 7 tests
python3 scripts/demo.py             # shim 2 / replace 0
```
