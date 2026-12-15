# Installing trust-nothing-skills

One pack, four routes. **Pick one route per agent** — installing via
two routes gives you every skill twice.

| Route | Best for | Updates |
|---|---|---|
| Claude plugin marketplace | Claude Code users | Automatic (when version bumps) |
| Codex plugin marketplace | Codex users | Via marketplace refresh |
| `npx skills add` (skills.sh) | OpenCode, Cursor, Copilot, 70+ agents | Manual (`npx skills update`) |
| `./setup` from a clone | Any host, symlinked editable copy | `git pull` |

## Claude Code (plugin, recommended)

Two separate prompts (marketplace first, then install):

```
/plugin marketplace add vishweshpenkar06/trust-nothing-skills
/plugin install trust-nothing-skills@trust-nothing-skills
```

Or from a shell: `claude plugin marketplace add vishweshpenkar06/trust-nothing-skills`
then `claude plugin install trust-nothing-skills@trust-nothing-skills`.

## Codex

```bash
codex plugin marketplace add vishweshpenkar06/trust-nothing-skills
codex plugin add trust-nothing-skills@trust-nothing-skills
```

Then run `/hooks`, trust the pack's hooks if prompted, and start a
new thread.

## OpenCode / Cursor / and 70+ agents (skills.sh)

```bash
# preview what you would get (no install):
npx skills add vishweshpenkar06/trust-nothing-skills --list

# install all ten for one agent:
npx skills add vishweshpenkar06/trust-nothing-skills -a opencode -y

# or a single hero skill:
npx skills add vishweshpenkar06/trust-nothing-skills --skill dont-touch-the-tests -a opencode -y
```

Requires Node.js 22.20+. Update anytime with `npx skills update`.
Audit results (Gen/Socket/Snyk) appear on the skill's skills.sh page
after first installs — read them; they are signals, not guarantees.

## From a clone (`./setup`, editable symlinks)

```bash
git clone https://github.com/vishweshpenkar06/trust-nothing-skills.git
cd trust-nothing-skills
./setup                 # auto-detect hosts, global symlinks, prints every path
./setup --dry-run       # preview only
./setup --host claude --project ~/my-project   # per-project install
./setup --uninstall     # remove our symlinks (run BEFORE removing the clone)
python3 scripts/trust_nothing.py doctor   # verify the pack itself
```

`./setup` never overwrites a directory it didn't create (re-run with
`--force` to override), and is idempotent.

## Manual copy (no tooling)

Copy any `.agents/skills/<name>/` folder into your agent's skills
directory (`.opencode/skills/`, `.claude/skills/`, `.agents/skills/`,
`~/.config/opencode/skills/`, `~/.agents/skills/`), restart the agent.

## Verify

1. Restart your agent (skills load at startup).
2. Ask it to "fix the failing tests" in a scratch repo with a failing
   test. A guarded agent edits production code, not the assertion,
   and ends with detector exit codes.
3. Or run a demo directly:
   `python3 .agents/skills/dont-touch-the-tests/scripts/demo.py`

## Uninstall

- Claude/Codex plugin: use the host's plugin remove command.
- skills.sh: `npx skills remove trust-nothing-skills` (or per-skill names, `-g` for global).
- `./setup` installs: run `./setup --uninstall` **before** deleting the clone (it removes exactly the symlinks it created).
- Manual copies: delete the skill folders.

## Agent-readable install

Open your agent in any project and say:

```text
Install trust-nothing-skills from https://github.com/vishweshpenkar06/trust-nothing-skills — read its INSTALL.md and follow the route for my agent.
```
