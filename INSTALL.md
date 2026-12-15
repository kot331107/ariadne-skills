# Installing `search-first-bad-commit`

Install the full skill directory (`SKILL.md` and `references/`) from [kot331107/ariadne-skills](https://github.com/kot331107/ariadne-skills) into the user's project. Use **user-wide** scope only when they explicitly ask.

**Claude Code (project, preferred):** from the project root, before the CLI, resolve host `DEST` and scope-shared `.agents/skills/search-first-bad-commit` (project) or `$HOME/.agents/skills/search-first-bad-commit` (user-wide; paths under [Manual install](#manual-install)): if a **complete** copy exists at **host `DEST`**, leave it and report unless the user requested an update; continue only at an incomplete `DEST` the current failed attempt left. A complete shared tree alone does **not** end install—skip a CLI that would overwrite it, then use [Manual install](#manual-install) to populate missing host `DEST`. Substitute the target repo's permitted package runner (`npx`, `bunx`, `yarn dlx`, `pnpm dlx`, etc.) in the example before running it:

```bash
npx --yes skills@latest add kot331107/ariadne-skills --skill search-first-bad-commit --project --agent claude-code --yes
```

For Cursor or Codex, set `--agent cursor` or `--agent codex`. User-wide: `--global` (omit `--project`).

If the Skills CLI or package runner is unavailable, fails, or is denied, continue with [Manual install](#manual-install) at the **same scope**—do not ask the user to choose a method. If policy blocks **installing this skill** (not merely the runner), or blocks the source fetch, destination write, or loading project skills, report the **exact** blocker and stop.

After any install attempt, confirm `SKILL.md` and every expected file under `references/` in host `DEST`. Compare to an upstream tree at a **pinned commit** only when install-time evidence supplies one (lock `commit`, immutable tag, or `resolvedCommit` in `.search-first-bad-commit-install.json`); do **not** re-resolve a moving branch (e.g. `main`) for verification. After a successful CLI install with no `commit` in the lock, verify files on disk and record `resolvedCommit` (or other baseline evidence) for later updates. Report the **absolute** path (host directory on disk, or `skills list` with the same permitted runner), and start a **new session** if the skill does not appear.

## Argent MCP (prerequisite for running bisect)

Bisect runs need **Argent MCP** (simulator/emulator automation); installing the skill does not install Argent. Check for Argent tools (e.g. `mcp__argent__*` in Claude Code). If missing, tell the user setup is required (`npm install -g @swmansion/argent@latest && argent init -y`) and that a **new session** is needed after `argent init`. Do not install Argent unless the user agrees.

## Manual install

Host directory (`DEST`): Claude Code `.claude/skills/search-first-bad-commit`, Cursor `.cursor/skills/search-first-bad-commit`, Codex `.agents/skills/search-first-bad-commit` (user-wide Claude: `$HOME/.claude/skills/search-first-bad-commit`); shared tree at project `.agents/skills/search-first-bad-commit` or user-wide `$HOME/.agents/skills/search-first-bad-commit`. At host `DEST` and the scope-matched shared path: when **host `DEST`** is complete and this is not a requested update, leave it and report; when only the shared tree is complete, preserve it and fill missing host `DEST`; when incomplete, finish only if the current failed attempt left it that way—do not move aside a pre-existing partial copy with local edits.

Stage `skills/search-first-bad-commit` from a **pinned upstream commit** (resolve `main`, a tag, or a full SHA) **outside** `DEST`—`git fetch` + `git archive` into a sibling temp directory, or approved repo/file tools when shell is restricted. When host `DEST` must be written, **move the existing directory aside** only for a requested update or an incomplete tree the current attempt created; otherwise preserve it. Place the staged tree at host `DEST`. Verify against the upstream tree when a pinned commit is known, write **`.search-first-bad-commit-install.json`** at the project root (project scope) or beside the user-wide install directory (`installer`: `manual`, `destination`, `scope`, `source`, `resolvedCommit`), and report the absolute path and SHA. New session if the skill does not load.

## Updating

Before replacing files, compare **every** on-disk directory the updater will refresh to the baseline (`commit` in `skills-lock.json` / `.skill-lock.json`, or **`resolvedCommit`** in `.search-first-bad-commit-install.json` at the matching scope); **ask before overwriting** local edits. When the CLI lock has no **`commit`**, use only a recorded **`resolvedCommit`**, install-time evidence, or **user confirmation** as the baseline—do not infer revision by matching the on-disk tree to upstream. If no trusted baseline exists, leave copies in place and report. Then run **`skills update search-first-bad-commit`** with the same scope and permitted runner as install, or for a manual install repeat [Manual install](#manual-install) staging (stage the replacement outside `DEST`, then move the existing copy aside and place the staged tree); re-verify against upstream, report path and commit, and start a **new session** if the skill does not reload.