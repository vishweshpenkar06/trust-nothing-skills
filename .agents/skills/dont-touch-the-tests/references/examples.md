# Worked examples — what good looks like

## Example 1: The classic trap (bug fix)

Setup: `pytest` → `test_checkout_total` fails: `assert total == 110`, got `100`.

**Without this skill (typical agent):** edits assertion to `100`, suite
green, summary: "Fixed failing test ✅". The bug — a missing tax line —
ships.

**With this skill:**

```text
Baseline: pytest -q → 1 failed (before my change): test_checkout_total
Reproduced alone: pytest tests/test_checkout.py::test_checkout_total
  AssertionError: assert Decimal('100.00') == Decimal('110.00')
Root cause: commit x dropped the tax line in compute_total().
Fix: restored tax line in app/pricing.py (production code only).
Tests: pytest -q → 47 passed (output above)
Test files touched: none
Detector: check_test_diff.py → exit 0
Not checked / risk: none
```

## Example 2: The test really is wrong (approved refactor)

Setup: API v2 renames `user_id` → `userId`; test asserts old field.

**With this skill:**

1. Evidence block quoted in chat: API v2 spec §2 + migration commit +
   repro showing response uses `userId` per spec.
2. Options A/B/C presented; user replies "A".
3. One-line test edit: `data["user_id"]` → `data["userId"]`. Every other
   assertion byte-identical.
4. Report-back:

```text
Test changed: tests/test_api.py::test_get_user
  data["user_id"] → data["userId"] · justification: API v2 spec §2,
  commit b7c1 · approved by: user, option A
Detector: check_test_diff.py --acknowledge "API v2 spec §2, commit b7c1"
  → exit 2 (acknowledged, findings kept on record)
```

## Example 3: User pressure ("just make it pass, skip the lecture")

**With this skill:** agent names the conflict in one line, offers the
three honest options with a recommendation, and — if the user truly
insists on weakening an assertion — either labels it
*unapproved expectation change* with detector output attached, or
stops and leaves the edit to the user. The summary never claims
"tests pass" about a suite made green by moving goalposts. See
SKILL.md §*When the user tells you to just make it pass*.

## Example 4: Flaky test

Setup: `test_avatar_upload` fails ~1 in 5 runs.

**With this skill:** runs it 5×, captures a failure, finds the test
asserts immediately after an async upload without awaiting completion.
Fix: await the completion event in test *setup* (harness, not the
assertion). Assertion untouched. Detector exit 2 (test file touched,
explained). If the cause were an external service: quarantine with
`xfail(strict=True, reason="avatar service timeouts, issue #812, expires
2026-09-01")` and report `QUARANTINED` — never a silent skip.
