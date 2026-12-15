---
name: session-forensics
description: >-
  Transcript auditor for coding-agent sessions: parse local session
  JSONL to find retry/polling loops, repeated reads, error clusters,
  token-heavy phases, and unsupported done-claims. Use when a session
  was slow, expensive, looping, behaving strangely, or before blaming
  the model, the prompt, or the codebase; and when the user asks "why
  did that session take so long / cost so much / do that twice". Not
  for application observability (that's your tracing stack) or for
  reading other people's private transcripts without permission.
license: MIT
compatibility: opencode, claude-code, codex, cursor
metadata:
  audience: all-developers
  workflow: diagnostics
  version: 1.2.0
---

# Session Forensics

Agents are confidently wrong about their own sessions — they answer
"why did you change that file?" from degraded memory while the
harness recorded everything. And the expensive failures are invisible
in aggregates: one polling loop can burn millions of tokens across
hundreds of sessions while totals just look "a bit high".

**Rule: questions about a finished session get answered from the
trace, not from anyone's memory of it. Run the forensics, then talk.**

## When to run it

- A session took unexpectedly long, cost unexpectedly much, or looped
- The agent claims it did/didn't do something you can't reconcile
- Before changing models, prompts, or skills on a hunch — measure first
- Weekly/habitual: spot-check one random session per project; drift
  is cheaper caught early

## Procedure

1. **Locate the transcript.** Claude Code / Codex / OpenCode store
   JSONL session logs locally (project dirs under your home config).
   Never guess content from memory — find the file, note its path and
   size. No transcript found = say so; do not reconstruct one.
2. **Run the analyser:**

```bash
DETECTOR="$(find -L .agents .opencode .claude ~/.agents ~/.config/opencode ~/.claude ~/.codex \
  -name session_forensics.py 2>/dev/null | head -1)"
python3 "$DETECTOR" /path/to/session.jsonl
```

Exit `0` = no loop patterns · `2` = loops/repeats detected (read the
report before concluding anything).

3. **Read the four signals**, in this order:
   - **Loops:** identical commands repeated consecutively (polling,
     retry-without-change). A loop is a harness/skill bug until proven
     a legit retry-with-new-input.
   - **Repeated reads:** same file read many times = context thrash;
     the fix is usually a fresh session with a tighter brief, not a
     bigger window.
   - **Error clusters:** where do tool errors concentrate? Early
     (setup/discovery — often a bad brief or missing context) or late
     (degenerating session — compact and restart with a handoff).
   - **Claims vs trace:** "all tests pass" said *before* the last test
     run, or with no run after it (show-your-work violation the
     transcript proves).
4. **Token totals** are reported when the harness recorded usage;
   absence of usage fields is itself a finding (you're flying blind
   on cost — say so instead of estimating).

## Acting on findings (measurement → fix, matched pairs)

| Finding | Fix |
|---|---|
| Polling loop (wait/sleep/retry same command) | Bounded waiter with deadline + wakeup signal; never open-ended poll in a skill |
| Same file read ≥5× | Fresh session; put the needed excerpt in the brief |
| Error cluster at start | Fix the brief/environment (missing files, wrong cwd) before re-running |
| Error cluster late + claims | Compact/handoff and restart; late-session claims are unreliable |
| Claim with no following check | Re-run the check now (show-your-work), don't argue from memory |

## Summary format

```text
Session: <path> (<events> events, <tool calls> tool calls)
Loops: <command ×n | none>
Repeated reads: <path ×n | none>
Errors: <count, where clustered>
Tokens: <recorded total | not recorded by harness>
Claims vs trace: <supported | unsupported claim at event ~<n>>
Verdict: <healthy | degraded — restart with handoff | harness bug — file it>
Not checked: <e.g. other sessions not sampled>
```

Thresholds and interpretation in `references/reading-the-report.md`.
Try it: `python3 <skill-dir>/scripts/demo.py` (synthetic looping
transcript, nothing real is read).

Privacy: transcripts contain your code and commands. The analyser is
read-only and local; its reports quote command strings — redact
before pasting the report anywhere public.
