# Always-on snippet (optional, for teams)

Skills load when the agent judges a task relevant. If your agent
sometimes doesn't trigger this skill, paste these three lines into
your project's `AGENTS.md` / `CLAUDE.md` / `.cursor/rules` — they take
10 seconds and make test-honesty a standing repo rule:

```markdown
## Test honesty (standing rule)
- Never weaken, delete, skip, or edit a test/assertion to make a build
  pass. Fix production code instead.
- If a test seems wrong: show evidence + options and get approval
  naming the test file before editing it.
- Before claiming done: run the suite, paste output, and run
  check_test_diff.py from the dont-touch-the-tests skill; report its exit code.
```

Named approval + detector exit in every summary — that is the whole
habit. Everything else in the skill is commentary.

## Where agents actually run the script from

Your agent's working directory is usually **your project root**, not
the skill folder — so a bare `scripts/check_test_diff.py` path will
not resolve. Locate it once per session:

```bash
DETECTOR="$(find -L .agents .opencode .claude ~/.agents ~/.config/opencode \
  -name check_test_diff.py 2>/dev/null | head -1)"
python3 "$DETECTOR" --repo . --base main
```

(Paths are searched in typical project-local and global skill dirs.
If your install lives elsewhere, substitute its absolute path.)
