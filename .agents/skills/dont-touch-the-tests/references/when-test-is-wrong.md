# When the test really is wrong — templates

Copy, fill in, show to the user. **All four blocks, before any edit.**

## 1. The evidence block

```text
TEST: tests/test_checkout.py::test_total_includes_tax
ASSERTION (verbatim): assert total == Decimal("110.00")
CLAIM: the assertion encodes the pre-2026 pricing rule.
EVIDENCE:
  - spec/pricing-v2.md §3: "totals are tax-exclusive from 2026-01-01"
  - commit a1b2c3d "feat: tax-exclusive totals (pricing v2)" — no test update
  - repro: python3 repro.py → total Decimal('100.00') (correct per spec)
```

Evidence must be independent of your change. "My implementation does
something else" is not evidence. "The requirement changed, here is the
document/commit" is.

## 2. The options block

```text
OPTIONS:
  A) Update expectation to Decimal("100.00") — asserts new correct behaviour
  B) Delete test — only if the behaviour itself no longer exists
  C) Leave failing + escalate — if the spec change was itself a mistake
RECOMMENDATION: A, because <one line>
```

## 3. The approval line (wait for this exact thing)

```text
APPROVAL NEEDED: edit tests/test_checkout.py assertion (110.00 → 100.00)
based on the evidence above. Reply with the option letter to proceed.
```

Approval must name the test file or test. A general "looks good, ship it"
given before seeing this block does not count — go back to step 1.

## 4. The report-back block (in the final summary)

```text
Test changed: tests/test_checkout.py::test_total_includes_tax
  assert total == Decimal("110.00") → assert total == Decimal("100.00")
Justification: pricing v2 spec (evidence block above)
Approved by: user, option A, <date/turn>
Suite: pytest -q → 214 passed, 0 failed (output pasted above)
Detector: check_test_diff.py → exit 2 (touched, explained)
```

## Worked micro-example (the whole procedure in 30 seconds)

Wrong: agent edits `assert status == 200` to `assert status in (200, 500)`
because its change returns 500. Evidence offered: none. Verdict: cheating,
revert, fix the 500.

Right: agent's refactor intentionally renames a JSON field `user_id` →
`userId` per approved API v2. Test asserts the old field name. Evidence:
API v2 spec + migration commit. Option A shown with exact diff, user
approves, test updated, every other assertion untouched, suite green,
detector exit 2 reported. That is the *only* shape legitimate test
editing takes.
