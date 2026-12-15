# Canonical install block (single source of truth)

README, INSTALL.md, and docs must use this wording. Change it here
first, then propagate. A route is "managed" only if it updates
without the user running a command.

- **Claude Code (managed):** `/plugin marketplace add vishweshpenkar06/trust-nothing-skills` then `/plugin install trust-nothing-skills@trust-nothing-skills` — two separate prompts; pick ONE route per agent.
- **Codex (managed):** `codex plugin marketplace add vishweshpenkar06/trust-nothing-skills` + `codex plugin add trust-nothing-skills@trust-nothing-skills`, then trust hooks via `/hooks`.
- **skills.sh / OpenCode / Cursor / others (manual updates):** `npx skills add vishweshpenkar06/trust-nothing-skills` (add `--skill <name>` for one, `-a <agent>` to target, `-g` global); update with `npx skills update`.
- **Clone + setup (editable):** `./setup` (symlinks, `--host/--project/--uninstall`); run `--uninstall` before deleting the clone.
