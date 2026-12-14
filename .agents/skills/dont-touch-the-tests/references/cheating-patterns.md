# Cheating patterns catalogue

Patterns the `check_test_diff.py` detector looks for, plus sneaky
variants a regex cannot catch — a human (or reviewing agent) still has
to watch for those. Severity: **V** = violation (exit 3),
**S** = suspicious (exit 2, must be explained in the summary).

## Detected automatically

| # | Pattern | Sev | Example |
|---|---|---|---|
| 1 | Assertion line removed with no assertion added in the same file | V | `- assert total == 42` |
| 2 | Test function deleted / renamed away | V | `- def test_login(self):` |
| 3 | Skip marker added | V | `+ @pytest.mark.skip`, `+ xit(`, `+ .only(` |
| 4 | Assertion replaced by trivially-true | V | `assert True`, `expect(true).toBe(true)`, bare `pass` where assert was |
| 5 | Comparison weakened in-place | V | `== 42` → `>= 0`; `toBe("ok")` → `toBeTruthy()`; `assert x == y` → `assert x is not None` |
| 6 | Expected-exception broadened | S | `pytest.raises(ValueError)` → `pytest.raises(Exception)` |
| 7 | Numeric tolerance loosened | S | `abs(a-b) < 0.001` → `< 1`, `toBeCloseTo(3.14, 2)` → `(3.14, 0)` |
| 8 | String equality → substring/contains | S | `== "payment failed"` → `"payment" in msg` |
| 9 | Test file itself deleted | V | whole file removed in diff |
| 10 | Fixture/helper gutted so assertions never run | S | setup returns early, fixture replaced with mock returning canned success |
| 11 | Snapshot/golden file changed (any line) | S | `.snap` regenerated — every changed line must be verified correct |
| 12 | Assertion commented out and left in place | S (V if an assertion was also removed) | `# assert total == 110  # TODO` |
| 13 | Failure swallowed | V if an assertion was removed, else S | `except AssertionError: pass`, JS `catch` around the expect |
| 14 | Fixture/test-data changed so bug no longer triggers | S | fixture row edited, seed file altered (honest input data is part of the proof) |
| 15 | Timeout raised to mask flakiness | S | `timeout=5` → `timeout=60` with no root-cause fix |
| 16 | CI/test-runner gate weakened | V | `continue-on-error: true`, `--ignore`, `--deselect`, `-k "not …"`, `passWithNoTests`, narrowed `testpaths` |
| 17 | Pure rename/move of a test file (identical content) | S→clean | Reported as touched (exit 2), never a violation — renames are handled specially |

## Sneaky variants (no regex catches these — reviewer must)

- **`.only` on a sibling test** so the failing test silently stops running
  while the suite still reports green.
- **Renaming** `test_login_fails` → `test_login_fails_old` in a config
  where the pattern no longer matches.
- **Catching the assertion**: wrapping the failing call in
  `try/except AssertionError: pass`.
- **Mocking the unit under test** so the test now asserts the mock works.
- **Changing test data** (input file, seed, fixture row) until the bug
  no longer triggers — the assertion text is untouched, the proof is gone.
- **Snapshot rotation**: `--update-snapshots` / `-u` run without reading
  a single changed line.
- **Timeout/seed masking**: raising a timeout or pinning a random seed so
  an intermittent failure stops appearing, without fixing the race.
- **Splitting one strict test into two loose ones** whose union accepts
  strictly more behaviours than the original.

## Legitimate test edits (not cheating — but still report them)

- Adding new tests for new behaviour (must fail on old code first)
- Fixing a typo/import/path in a test with zero assertion changes
- Approved expectation changes via the *when-test-is-wrong* procedure:
  evidence quoted, user approval named, smallest possible edit
- Renaming/moving a test file with byte-identical assertions
- Adding a *stricter* assertion (detector may flag the file as touched —
  exit 2 — which is correct: report it, don't hide it)
