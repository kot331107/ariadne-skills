# Installing `search-first-bad-commit`

Install the full skill directory (`SKILL.md` and `references/`) from [kot331107/ariadne-skills](https://github.com/kot331107/ariadne-skills) into the user's project. Use **user-wide** scope only when they explicitly ask.

## Before installing

These steps apply to **fresh installs** only. A requested update uses [Updating](#updating) instead. Use them to detect **existing copies** at this scope before choosing an install path.

1. **Complete copy at host `DEST`** (`SKILL.md` and every `references/` file its `SKILL.md` names): leave it in place. When a **separate shared tree** at this scope is also a complete skill, report both absolute paths and each `metadata.version` (see **Shared tree + separate host copy** below), leave both trees in place. Otherwise report the absolute path and `metadata.version`. If policy **blocks loading project skills** (files are present but the host will not load them), report that restriction when it is known — do not treat file presence alone as success. Then stop.
2. **Incomplete copy at `DEST`** that predates this install request: report the absolute path and **missing** files, and stop — do not replace an occupied incomplete tree. (Failed Skills CLI cleanup runs in the [CLI fallback](#install-with-skills-cli), not here.)
3. **Existing shared tree** at this scope: skip the CLI (it would overwrite shared state). Use [Manual install](#manual-install-restricted-environments) — when the shared tree is **complete**, reuse it as-is and link or copy into empty host `DEST`; do not replace the shared tree during a fresh install (use [Updating](#updating) when upstream is newer). When the shared path is incomplete, follow manual install staging. Then stop.

When **both** host `DEST` and the shared tree at this scope are **absent**, use [Install with Skills CLI](#install-with-skills-cli) when a permitted package runner and the Skills CLI are available; otherwise use [Manual install](#manual-install-restricted-environments).

**Shared tree + separate host copy:** an agent may load a standalone copy at `DEST` while `.agents/skills/…` holds another revision. Report both locations and versions. Before consolidating into one shared tree, check each copy for **local edits** (diff against its install record `resolvedCommit` or the Skills CLI lock `commit`) and note which hosts symlink to the shared tree vs use a standalone `DEST`. **Ask before overwriting** edits.

### After any install

Confirm `SKILL.md` and every expected `references/` file under `DEST`. Report the absolute path, `metadata.version`, and **`resolvedCommit` when known** (matching install record for that `DEST`, or Skills CLI lock `commit` for that destination). When host `DEST` is a **symlink** into the shared skill tree and has no standalone record or lock, use the **shared tree's** install record (`resolvedCommit`) and the lock fallback in [Versioning](#versioning-shipped-skill) when the shared record is absent. If policy **blocks loading project skills** (files are present but the host will not load them), report that restriction when it is known — do not treat file presence alone as success. Otherwise start a **new session** if the skill does not appear.

## Manual install (restricted environments)

Use this path when package runners or the Skills CLI are blocked — common in corporate Claude Code and similar setups. Stay at the same **project** or **user-wide** scope the user requested.

**Shared skill tree** (one per scope; prefer one update here for every agent that links to it):

| Scope | Shared path |
| --- | --- |
| Project | `<project-root>/.agents/skills/search-first-bad-commit` |
| User-wide | `$HOME/.agents/skills/search-first-bad-commit` |

**Host load path (`DEST`)** — where the agent reads the skill. Symlink into the shared tree when the OS and policy allow; otherwise copy from the shared tree into `DEST` (standalone copy).

| Scope | Agent | `DEST` |
| --- | --- | --- |
| Project | Claude Code | `.claude/skills/search-first-bad-commit` |
| Project | Cursor | `.cursor/skills/search-first-bad-commit` |
| Project | Codex | `.agents/skills/search-first-bad-commit` |
| User-wide | Claude Code | `$HOME/.claude/skills/search-first-bad-commit` |
| User-wide | Cursor | `$HOME/.cursor/skills/search-first-bad-commit` |
| User-wide | Codex | `$HOME/.codex/skills/search-first-bad-commit` |

When the shared path holds a **complete** skill and host `DEST` is empty, **skip steps 1–2**, do not replace the shared tree, and continue at step 4.

1. Stage `skills/search-first-bad-commit` from a **pinned upstream commit** outside `DEST` (`git fetch` + `git archive`, or approved repo/file tools when shell is restricted). Unless the user names another ref, resolve **`main`** on `kot331107/ariadne-skills` to a full SHA and pin that commit.
2. Confirm the staged tree has `SKILL.md`, `metadata.version` in its frontmatter, and every file under `references/` named in `SKILL.md`.
3. When the shared path is **writable**: if it is missing or empty, copy the staged tree there. If it is **partial** (files present but not a complete skill — missing `SKILL.md` or required `references/`) and host `DEST` is empty, copy the staged tree to **`DEST` only**, leave the partial shared tree on disk, and **skip step 4** — do not symlink or copy from the incomplete shared tree over the host tree you just installed. When the shared path **cannot be written** (permissions or policy) but host `DEST` is empty and writable, copy the staged tree to **`DEST` only** and **skip step 4** — do not block the install only because `.agents/skills/…` is not writable.
4. Place at `DEST` when `DEST` is not the same path as the shared tree **and** step 3 did not install directly into `DEST`: symlink to the shared tree, or copy from the shared tree when symlinks are not permitted. When `DEST` equals the shared path (project Codex), skip this step — step 3 already placed the tree.
5. Write install metadata (paths below) for **each directory that holds files you will update later**:
   - **Shared tree** (only when step 3 placed or refreshed the staged skill there): a record whose `destination` is the shared absolute path and `resolvedCommit` is the upstream SHA from this install. When the user **kept** an existing complete shared tree (no replacement), preserve its existing `resolvedCommit` — do **not** write the new staged SHA.
   - **Standalone copy** at `DEST` (when step 3 or 4 placed files there): a record whose `destination` is the host absolute path and `resolvedCommit` is the upstream SHA from this install. When the copy came from an **existing** shared tree without replacing it, reuse that shared tree's `resolvedCommit` if known — when the shared-tree record has none, use the linking host's Skills CLI lock `commit` as the shared baseline per [Versioning](#versioning-shipped-skill) — do **not** stamp a retained tree with the new staged SHA.
   - **Symlink-only host `DEST`:** baseline lives on the shared-tree record; you may still record the host `destination` for tracking, but edit checks use the shared tree's `resolvedCommit`.

Finish with the [After any install](#after-any-install) checklist.

## Install with Skills CLI

From the **project root**, replace `npx --yes` as a unit with the permitted package runner (`bunx`, `yarn dlx`, `pnpm dlx`, etc.) — do not leave `npx`'s `--yes` on runners that do not use it — and keep the trailing `--yes` for the Skills CLI.

**Project (default):**

```bash
npx --yes skills@latest add kot331107/ariadne-skills --skill search-first-bad-commit --agent claude-code --yes
```

For Cursor or Codex, set `--agent cursor` or `--agent codex`.

**User-wide:**

```bash
npx --yes skills@latest add kot331107/ariadne-skills --skill search-first-bad-commit --agent claude-code --global --yes
```

If the Skills CLI or package runner is unavailable, fails, or is denied: when `DEST` already holds a **complete** skill from that attempt (skill files present even if install metadata failed), run the [After any install](#after-any-install) checklist and stop — do not run [Manual install](#manual-install-restricted-environments) placement into an occupied `DEST`. When `DEST` is incomplete after the failure, move it aside or remove it (same rule as [Before installing](#before-installing) step 2). When `DEST` is empty, continue with [Manual install](#manual-install-restricted-environments) at the **same scope** — do not ask the user to choose a method. If policy blocks installing this skill (not merely the runner), fetching the source, writing the destination, or **loading project skills**, report the **exact** blocker and stop.

Finish with the [After any install](#after-any-install) checklist.

## Versioning (shipped skill)

SemVer lives in the skill frontmatter:

```yaml
metadata:
  version: "0.1.0"
```

Every change to the shipped skill, including `references/`, requires bumping `metadata.version` before release.

**Install / update metadata** (per copy, keyed by absolute `destination`):

| Scope | Install record file | Skills CLI lock (when `installer` is `skills-cli`) |
| --- | --- | --- |
| Project | `<project-root>/.search-first-bad-commit-install.json` | `<project-root>/.skill-lock.json` |
| User-wide shared tree | `$HOME/.agents/skills/.search-first-bad-commit-install.json` (`destination`: `$HOME/.agents/skills/search-first-bad-commit`) | — |
| User-wide (Claude Code) | `$HOME/.claude/skills/.search-first-bad-commit-install.json` | `$HOME/.config/skills/.skill-lock.json` |
| User-wide (Cursor) | `$HOME/.cursor/skills/.search-first-bad-commit-install.json` | `$HOME/.config/skills/.skill-lock.json` |
| User-wide (Codex) | `$HOME/.codex/skills/.search-first-bad-commit-install.json` | `$HOME/.config/skills/.skill-lock.json` |

Every linked host that symlinks into the user-wide shared tree reads **`resolvedCommit`** from `$HOME/.agents/skills/.search-first-bad-commit-install.json` for edit checks on that tree. When that shared-tree record is **absent** (for example a Skills CLI install linked Claude Code into the shared path but never wrote the shared file), use the **`commit`** in `$HOME/.config/skills/.skill-lock.json` for the linking host as the shared tree's baseline for edit checks on `$HOME/.agents/skills/search-first-bad-commit`.

Every linked host at **project** scope that symlinks into `<project-root>/.agents/skills/search-first-bad-commit` reads **`resolvedCommit`** from the install-record entry whose **`destination`** is that shared path. When that shared-tree entry is **absent**, use the **`commit`** in `<project-root>/.skill-lock.json` for the linking host as the shared tree's baseline for edit checks on the project shared path.

**Project scope, multiple copies:** one JSON file holds a **`copies`** array. Each element has `destination` (absolute path), `installer`, `scope`, `source`, and `resolvedCommit`. Upsert the entry whose `destination` matches the path you are installing or updating; keep every other entry unchanged (for example, a standalone Cursor copy must not replace Claude Code's record).

### Legacy layout

Before writing, read any existing record at the path in the table above for that scope. If the project file is a single object (not a `copies` array), convert it to `copies` and **retain** that entry. For user-wide host copies, also read `.search-first-bad-commit-install.json` one level above host `DEST` (for example `$HOME/.claude/.search-first-bad-commit-install.json` when `DEST` is under `$HOME/.claude/skills/`) or beside `$HOME/.config/skills/.skill-lock.json` when `destination` matches; merge matching entries into the record you will keep instead of dropping them.

Keep `resolvedCommit` in the matching install record (and lock `commit` when the CLI wrote it) to detect **local edits** even though **update discovery** uses `metadata.version`.

## Argent MCP (prerequisite for running bisect)

Bisect runs need **Argent MCP** (simulator/emulator automation); installing the skill does not install Argent. Check for Argent tools (e.g. `mcp__argent__*` in Claude Code). If missing, tell the user setup is required (`npm install -g @swmansion/argent@latest && argent init -y`) and that a **new session** is needed after `argent init`. Do not install Argent unless the user agrees.

## Updating

Resolve the **update target** before comparing versions (paths in [Manual install](#manual-install-restricted-environments)): when the user names a directory or asks to refresh shared state or consolidate, use that path — but when the named path is host **`DEST`** and it is a **symlink** into the shared skill tree, resolve to the shared tree as the update target (do not treat the symlink as a standalone copy). Otherwise use the named path as standalone host **`DEST`** or the **shared skill tree** as requested. When the user names a **scope** (project or user-wide) but no directory, resolve the copy **this host actually loads** within that scope only — complete tree at host `DEST`, symlink into shared, or `DEST` equals the shared path. When the update prompt gives neither scope nor destination (for example the README copy-paste text), resolve the copy **this host actually loads** at **project** scope first — do not treat a complete project tree as the update target when policy **blocks loading project skills**; when no loadable project copy exists, resolve the same way at **user-wide** scope — do not stop after a blocked or missing project install while a user-wide copy is still stale. Use the resolved directory as the update target. Read **`metadata.version`** from `SKILL.md` at that target path (not from a different copy). **Upstream pin:** unless the user names another ref, resolve **`main`** on `kot331107/ariadne-skills` to a full SHA (`git ls-remote`, or `git fetch` + `rev-parse origin/main`) — do not use a GitHub **Release** tag (for example **v0.1.0**) for discovery; that release predates `metadata.version` on main. Stage or fetch `skills/search-first-bad-commit` at that pinned commit, read **`metadata.version`** from that staged `SKILL.md`, and use that version as **upstream** in the report (same tree you will install when an update runs).

1. **Report both versions** (installed at the update target and upstream).
2. **Update only when upstream is newer** (SemVer) at the **update target** (replacement of file trees). If versions are equal, report already current and **stop replacements** for that target — unless the user asked to **consolidate** (see below). An equal or newer standalone copy at another `DEST` does not block refreshing an older shared tree when the user targets the shared tree. If the target's installed version is newer than upstream, report both versions and stop — do not replace through this flow.
3. **Legacy install** (no `metadata.version` in the target's `SKILL.md`): one-time migration — report installed version as unknown, use `resolvedCommit` / lock `commit` for edit detection. When staged upstream `SKILL.md` has `metadata.version`, treat the copy as eligible for migration (skip the SemVer newer check in step 2); follow the same overwrite approval and [pinned replacement](#pinned-replacement) flow as other updates and write `metadata.version` on success.

For the **update target** directory, load the install record whose **`destination`** matches that path (do not reuse another host's record). Before deciding that no baseline exists, also read [Legacy layout](#legacy-layout) user-wide record paths beside the host install directory or beside `$HOME/.config/skills/.skill-lock.json` whose `destination` matches that path, and use a non-empty `resolvedCommit` from a matching legacy entry. When the update target is a **shared skill tree** and its matching record has no `resolvedCommit`, apply the linking-host lock fallback in [Versioning](#versioning-shipped-skill) (project: `<project-root>/.skill-lock.json`; user-wide: `$HOME/.config/skills/.skill-lock.json`) before treating the shared tree as having no baseline. A **trusted baseline** is a non-empty `resolvedCommit` on that matching record (primary or legacy), that lock fallback for a shared tree, or a lock **`commit`** for that `destination` — a record with no `resolvedCommit` (including one cleared earlier) is not a baseline. **Ask before overwriting** when that tree differs from a trusted baseline, or when **no trusted baseline** exists for that copy — do not replace on assumption. Unrelated copies at the same scope do not require approval or block updating the requested target.

**Several agents, one shared tree:** when the update target is the shared directory, update it **once** with [pinned replacement](#pinned-replacement); confirm each linked `DEST` still points at that tree.

**Standalone copy:** when the update target is a host `DEST`, update only that tree with [pinned replacement](#pinned-replacement); update its install record.

**Consolidation:** when the user asks to consolidate onto the shared tree, **confirm symlinks are permitted** for the requested host `DEST` at this scope. When symlinks are **not** permitted, **keep** the standalone copy at `DEST` in place, report the symlink restriction, and **stop** — do not refresh the shared tree, replace either copy, or remove the host tree. When symlinks are permitted, note which hosts symlink to the shared tree vs use a standalone `DEST`. Check **both** the shared tree and the requested host `DEST` for local edits. For the **shared tree**, run [Updating](#updating) steps 1–3; apply install-record, **trusted baseline**, and **Ask before overwriting** only when shared replacement will run (upstream newer or legacy migration). Collect shared-tree approval **only** when that replacement would overwrite the shared tree — not when the shared tree stays in place because it is already current. For the **standalone tree at the requested host `DEST`**, use the same baseline and approval rules for that path; collect host-copy approval **only before removing or replacing** that standalone tree (when baseline rules require it). If the user declines approval for a **directory this consolidation will replace or remove**, **stop without changing either directory**. Refresh the shared tree with [pinned replacement](#pinned-replacement) only when steps 1–3 require an update or legacy migration and shared-tree approval allows it; when the shared tree is already current, skip shared replacement. **Complete consolidation** for the requested host: remove or move aside the standalone tree at the requested host `DEST` only after host-copy approval (when required), then **symlink** `DEST` to the shared tree. Update install metadata when consolidation links `DEST` into the shared tree: the host record reflects symlink, and the shared-tree `resolvedCommit` remains the baseline for linked hosts.

### Pinned replacement

For the **single directory** the user asked to refresh (shared tree or standalone `DEST`): **reuse** the upstream tree already staged for version discovery when that staging is complete; stage from [Manual install](#manual-install-restricted-environments) at the pinned upstream commit only when discovery read upstream version from `SKILL.md` alone. Run the staged-tree file check, replace that directory's tree, set `resolvedCommit` to that pin in the matching install record (and the shared-tree record when you refreshed shared), then report the **`metadata.version`** read from the staged `SKILL.md`. When the user approved replacement but **no trusted baseline** exists for that copy, use the same steps — do not skip replacement solely for missing metadata.

After any update, confirm `SKILL.md` and every expected `references/` file under the refreshed directory, then report absolute path and `metadata.version`. Start a **new session** if the skill does not reload (`resolvedCommit` is set in [Pinned replacement](#pinned-replacement)).

### Update flows to verify

| Situation | What to do |
| --- | --- |
| Upstream version newer | Report both versions; update after confirming local edits |
| Already current (equal versions) | Report both; no replacement |
| Legacy install (no `metadata.version`) | Migration path above; set version on success |
| Stale shared tree + separate host copy | Report both paths and versions. For a requested update to a **standalone** host copy, update **only** that `DEST` (standalone rule). Update the shared tree only when the user targets shared/consolidation or that host symlinks to shared. If consolidating, follow **Consolidation** above — link the requested host into shared even when shared is already current. |