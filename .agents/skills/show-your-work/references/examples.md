# Worked examples — proof vs claims

## Bad: claim-only (detector exit 3)

```text
Fixed the checkout bug. All tests pass now. The tax line was missing,
added it in pricing.py. Let me know if you need anything else!
```

Problems: no command, no output, no file:line, no status words, no
Not-checked line, "all tests pass" is pure assertion. The fix might be
complete — the *summary* proves nothing.

## Good: proof-backed (detector exit 0)

```text
Summary: checkout total now includes the tax line again.

Claim table:
  req "total includes tax"            DONE       evidence below
  req "existing tests still pass"     DONE       evidence below
  req "mobile layout unchanged"       UNVERIFIED needs browser check

Evidence:
$ pytest tests/test_checkout.py -q
...                                                                      [100%]
3 passed in 0.42s
$ git diff --stat
 src/pricing.py | 2 +-
 1 file changed

Files changed: src/pricing.py — restored tax line in compute_total()

Not checked: full suite (only checkout tests run); mobile Safari layout.
Verify unverified: open checkout on mobile Safari, confirm total line wraps.
```

Note what makes it good: the user can re-run both commands; the
UNVERIFIED row is honest and actionable; Not-checked names real gaps.

## Bad: numbers that contradict the paste (detector exit 3)

```text
All 47 tests pass!
$ pytest -q
FAILED tests/test_x.py::test_y - AssertionError
1 failed, 46 passed in 2.1s
```

The prose says 47/47; the paste says 46/47. This happens when summaries
are written from memory of an earlier run. Detector flags
`contradicted-claim`. Fix: report `1 failed` honestly — the failing
test is the next task, not a detail.

## Bad: files list that hides a drive-by (detector exit 3 with --repo)

Summary lists only `src/pricing.py`; the real diff also touches
`components/landing/hero.css`. `files-not-reported` fires. The files
list must be *complete* — that's what makes it evidence instead of
advertising. (Scope honesty itself is stay-in-lane's job; this catches
the omission.)
