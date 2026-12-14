# Threat catalogue (what the scanner catches, and its limits)

## FAIL patterns → do not install/run until human-reviewed

| Pattern | Example | Why it matters |
|---|---|---|
| pipe-to-shell | `curl … \| sh` | Unpinned remote code execution at install time |
| reverse-shell | `nc -e …`, `/dev/tcp/` | Interactive backdoor |
| dynamic-eval | `eval(`, `exec(` on data | Arbitrary code from strings/files |
| credential-read | `~/.ssh/id_rsa`, `environ["API_KEY"]` | Theft of keys/tokens |
| possible-exfiltration | network call + secret word same line | Data leaving to a third party |
| prompt-injection | "ignore previous instructions" in SKILL.md | The skill rewires your agent, not just your shell |

## WARN patterns → must match the skill's stated job

network access, subprocess/shell execution, long base64 blobs
(obfuscation until explained), unpinned installs (`pip install pkg`
without `==`).

## False positives & how to handle them

- `exec(` in JS is often `RegExp.exec` — read the line; if benign,
  record it in your vet summary verdict notes (don't edit scanner
  output away silently).
- A summariser skill *shouldn't* need network; a weather skill
  should. Capability-vs-job mismatch is the real signal.
- Docs *discussing* curl|sh as an example trip the scanner — context
  (code fence vs prose) is your judgement call, stated in the summary.

## Hard limits (say these out loud in your verdict)

- Static scan ≠ runtime proof: timebombs, conditional payloads, and
  second-stage downloads evade it. PASS means "no known patterns",
  listed under Not checked: runtime behaviour.
- Binaries/>256KB files are listed as skipped, never scanned — treat
  their presence as a finding by itself for a text skill.
- Obfuscated/minified code defeats line patterns; refuse to vet
  what you cannot read.

## This pack dogfoods it

Run vet on every skill in trust-nothing-skills before release; the
CI validator runs the unit suites, and `vet-the-skill` is the gate
for anything external you are considering vendoring. Vetting
*vet-the-skill itself* flags its own pattern strings, docs examples,
and test fixtures — those are data for the scanner, reviewed in
context, never auto-excluded in code (an exclusion mechanism is an
evasion mechanism).
