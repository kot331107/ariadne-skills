# Installing `search-first-bad-commit`

Install the full skill directory (`SKILL.md` and `references/`) from [kot331107/ariadne-skills](https://github.com/kot331107/ariadne-skills) into the user's project. Use **user-wide** scope only when they explicitly ask.

**Claude Code (project, preferred):** from the project root, replace `npx --yes` as a unit with the permitted package runner (`bunx`, `yarn dlx`, `pnpm dlx`, etc.)—do not leave `npx`'s `--yes` on runners that do not use it—and keep the trailing `--yes` for the Skills CLI:

```bash
npx --yes skills@latest add kot331107/ariadne-skills --skill search-first-bad-commit --agent claude-code --yes
```

For Cursor or Codex, set `--agent cursor` or `--agent codex`. User-wide: add `--global`.

**Preflight** (fresh installs only—requested updates go to [Updating](#updating)): resolve host `DEST` and shared tree at the **requested scope and agent** (see [Manual install](#manual-install)): project shared `.agents/skills/search-first-bad-commit`, user-wide shared `$HOME/.agents/skills/search-first-bad-commit`. If a **complete** copy exists at **host `DEST`**, leave it and report—installation ends only when the requested host can load from complete host `DEST`. If **host `DEST`** is occupied but **incomplete** (missing `SKILL.md` or expected `references/` files named in that tree's `SKILL.md`) and the current attempt did not create it, leave the copy in place, report the **absolute** path and **missing** files, and stop—manual install cannot replace an occupied destination. If **any** other pre-existing copy exists at host `DEST` or the shared path (not merely an incomplete tree the current attempt left at host `DEST`), **skip the CLI**—it would overwrite—and use [Manual install](#manual-install). Manual install may still place a pinned tree at an **empty** host `DEST` while preserving whatever is already on disk at the shared path (complete or partial).

If the Skills CLI or package runner is unavailable, fails, or is denied, continue with [Manual install](#manual-install) at the **same scope**—do not ask the user to choose a method. If policy blocks **installing this skill** (not merely the runner), or blocks the source fetch, destination write, or loading project skills, report the **exact** blocker and stop.

After any install attempt, confirm `SKILL.md` and every `references/` file named in host `DEST`'s `SKILL.md`; that file check completes verification when no exact revision is available. Compare to an upstream tree at a **pinned commit** only when install-time evidence supplies one (lock `commit`, immutable tag, or recorded `resolvedCommit`); do **not** re-resolve a moving branch (e.g. `main`) for verification. Retain any install-time evidence when present; report the revision as **unknown** when an exact commit cannot be established. Report the **absolute** path (host directory on disk, or `skills list` with the same permitted runner), and start a **new session** if the skill does not appear.

## Argent MCP (prerequisite for running bisect)

Bisect runs need **Argent MCP** (simulator/emulator automation); installing the skill does not install Argent. Check for Argent tools (e.g. `mcp__argent__*` in Claude Code). If missing, tell the user setup is required (`npm install -g @swmansion/argent@latest && argent init -y`) and that a **new session** is needed after `argent init`. Do not install Argent unless the user agrees.

## Manual install

Host directory (`DEST`) at requested scope: **project**—Claude Code `.claude/skills/search-first-bad-commit`, Cursor `.cursor/skills/search-first-bad-commit`, Codex `.agents/skills/search-first-bad-commit`; **user-wide**—`$HOME/.claude/skills/search-first-bad-commit`, `$HOME/.cursor/skills/search-first-bad-commit`, or `$HOME/.codex/skills/search-first-bad-commit` for the matching `--agent`. Shared tree: same scope paths as in **Preflight**. Do not move aside a pre-existing partial copy with local edits; **move host `DEST` aside** only for a requested update or an incomplete tree the current attempt created at host `DEST`.

Stage `skills/search-first-bad-commit` from a **pinned upstream commit** (resolve `main`, a tag, or a full SHA) **outside** `DEST`—`git fetch` + `git archive` into a sibling temp directory, or approved repo/file tools when shell is restricted. Confirm `SKILL.md` and every `references/` file named in the staged tree's `SKILL.md` **before** placing it at host `DEST` (required before moving an existing copy aside). Verify against the upstream tree when a pinned commit is known, write **`.search-first-bad-commit-install.json`** at the project root (project scope) or beside the user-wide install directory (`installer`: `manual`, `destination`, `scope`, `source`, `resolvedCommit`); for user-wide reads and updates, also check beside **`.skill-lock.json`** in the CLI global state directory (legacy location). Report the absolute path and SHA. New session if the skill does not load.

## Updating

Locate the installed copy for the **requested host and scope** (host `DEST` paths under [Manual install](#manual-install)). Honor the user's requested scope; if they did not specify one, use the copy the host **actually loads**. Choose the refresh path from that copy's recorded **`installer`** (`skills-cli` vs `manual` in the lock + **`.search-first-bad-commit-install.json`** whose **`destination`** matches—do not reuse another host's record; user-wide: check beside the install directory and beside **`.skill-lock.json`** in the CLI global state directory).

Upstream **`metadata.version`** in `SKILL.md` is a quoted SemVer string (`x.y.z`). **Maintainers bump it** whenever the skill body or bundled `references/` change.

1. **Compare versions first.** Read `metadata.version` from the installed copy's `SKILL.md` frontmatter and from upstream. If both are present and equal, report that the skill is current and **stop**.
2. **When versions differ** (or the installed copy has **no** version—treat that as a **one-time migration**): compare the installed `SKILL.md` body and bundled `references/` with upstream, summarize the changes for the user, and **update only when upstream is newer** (SemVer greater than installed, or installed missing a version). Do not downgrade a newer installed version.
3. **Local edits.** When a recorded source commit is available for that copy (lock **`commit`** or matching install record **`resolvedCommit`**), compare the on-disk tree to that commit. **Ask before replacing files** if local edits exist or cannot be ruled out (no trusted source commit, or the comparison is inconclusive). Do **not** re-resolve a moving **`ref`** solely to invent a baseline.

**`skills-cli`:** when overwrites are approved (or no local edits), run **`skills update search-first-bad-commit`** with the same scope and permitted runner as install.

**`manual`:** [Manual install](#manual-install) staging only—stage the replacement outside `DEST`, run the staged-tree file check, then move the existing copy aside and place the staged tree.

After any update, confirm `SKILL.md` and every `references/` file in host `DEST`; refresh or **clear** stale **`resolvedCommit`** in the matching install record from trusted evidence when the lock still omits **`commit`**. Report path, `metadata.version`, and revision (or **unknown**); start a **new session** if the skill does not reload.