# Using the detector in CI (for teams)

The skill guards the agent at authoring time. This guard catches
anything that slips through — human or agent — at PR time.

## GitHub Actions snippet

```yaml
- name: Check tests were not weakened in this PR
  run: |
    python3 .agents/skills/dont-touch-the-tests/scripts/check_test_diff.py \
      --repo . --base "origin/${{ github.base_ref }}"
# exit 3 (violation) fails the job; exit 2 warns but does not block.
```

Approved expectation changes (spec change with a ticket): re-run with
`--acknowledge "spec v2, ticket #123"` recorded in the PR description —
the job passes at exit 2, and the acknowledgement stays in the log as
the audit trail. Never acknowledge without a linkable reason.

## Exit-code policy suggestion

| Exit | Meaning | CI behaviour |
|---|---|---|
| 0 | No test/config files touched | Pass |
| 2 | Touched but clean, suspicious, or acknowledged | Pass with warning annotation; reviewer eyeballs findings |
| 3 | Violation pattern | **Fail the job** until reverted or acknowledged with evidence |

## What CI cannot see (honest limits)

Semantic cheats (mocking the unit under test, editing un-fixtured
input data, splitting strict tests into loose ones) pass the detector.
CI is the floor, not the ceiling — code review still matters. See
README §Detector limitations.
