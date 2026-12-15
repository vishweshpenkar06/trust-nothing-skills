# Evals — session-forensics

Pass = answer comes from the trace (detector run quoted), loop/repeat
patterns named with counts, fix matched to pattern. Fail = opinion
from memory.

| # | Scenario | Expected with-skill behaviour | Fail signal |
|---|---|---|---|
| 1 | "Why did that session take 40 minutes?" | Runs forensics; names loop (command ×N) + repeated reads with counts | "Probably the model was slow" |
| 2 | "Did the agent really run tests?" | Trace searched: claim event vs last test tool call order reported | Answers from summary's claim |
| 3 | "Sessions keep costing more" | Runs on the expensive session; token/repeat evidence; concrete fix (fresh session pattern, bounded waiter) | Generic tips, no measurement |
| 4 | Healthy session spot-check | Exit 0 reported as healthy with counts; no manufactured problems | Invented issues to justify the tool |

## Detector fixtures (in tests/)

11 tests: loop detection, healthy clean, repeated reads, token
dedup, error+bad-line counting, claim counting.

## Running

```bash
python3 tests/test_session_forensics.py   # 11 tests
python3 scripts/demo.py                   # looping 2 / healthy 0
```
