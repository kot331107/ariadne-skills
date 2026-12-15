# Installing `search-first-bad-commit`

You are installing the **`search-first-bad-commit`** skill from [kot331107/ariadne-skills](https://github.com/kot331107/ariadne-skills) into the user’s project (or user-wide if they ask). Install the **entire** skill directory: `SKILL.md` and everything under `references/`.

**Source (canonical):** `https://github.com/kot331107/ariadne-skills/tree/main/skills/search-first-bad-commit`

**Skill name:** `search-first-bad-commit`

For Claude Code in a managed environment, start with [Manual install](#manual-install) if package runners are restricted. Claude Code loads project skills directly from `.claude/skills/`. [Claude Code skill locations](https://code.claude.com/docs/en/skills#where-skills-live)

If `npx`, `bunx`, or the Skills CLI is unavailable, fails, or is denied, check whether the attempt already installed any files. For a fresh install, continue with **Manual install** at the same scope if your environment permits fetching and writing the skill files. The original install request covers that path. If an existing copy needs replacement, follow the overwrite check below. If the policy blocks the source fetch, the destination write, or loading project skills, report the specific block and stop. A denial of the install itself applies to every installation method.

---

## Argent MCP (prerequisite for running bisect)

The skill drives an iOS simulator or Android emulator through **Argent MCP**. Installing the skill does **not** install Argent.

Before the user runs a bisect, check whether Argent MCP tools are available (e.g. `mcp__argent__*` in Claude Code). If they are missing:

1. Tell the user Argent is required and offer setup:
   `npm install -g @swmansion/argent@latest && argent init -y`
2. Tell them to **start a new agent session** after `argent init` so MCP tools load.
3. **Do not** install Argent unless the user agrees; treat setup as a separate request.

---

## Install scope

- **Default:** **project** scope (skill available only in the current repo).
- **User-wide:** only if the user explicitly asks (e.g. “install for all my projects”).

---

## Install with the Skills CLI (preferred)

Use the [Skills CLI](https://skills.sh) (`skills` on npm). It detects the current coding agent (Cursor, Claude Code, Codex, and others), copies the skill into the correct location, and records the source in **`skills-lock.json`** at the project root (project scope) or **`.skill-lock.json`** in the CLI global state directory (user-wide install) for later updates.

From the **project root** (or explain which directory you are using), target the current host with `--agent`. These examples use `claude-code`. Use `cursor` or `codex` for those hosts. If the project uses Bun and the runner is permitted, substitute `bunx skills@latest` for `npx --yes skills@latest` throughout.

```bash
npx --yes skills@latest add kot331107/ariadne-skills --skill search-first-bad-commit --project --agent claude-code --yes
```

For **user-wide** install (only when requested):

```bash
npx --yes skills@latest add kot331107/ariadne-skills --skill search-first-bad-commit --global --agent claude-code --yes
```

If the CLI is unavailable or fails, use the manual install below and still record source (see **Record the source**). If the CLI succeeds but the lock has no **`commit`**, still complete **Verify after install** step 4.

### Verify after install

1. Resolve the on-disk directory from the CLI listing (paths only — **`skills list` does not report commit**):
   - **Project scope:** `npx --yes skills@latest list`
   - **User-wide:** `npx --yes skills@latest list --global`
   Read the matching lockfile entry (`skills-lock.json` at the project root for project installs; **`.skill-lock.json`** in the CLI global state directory for user-wide). Use **`commit`** when present (full SHA) as the installed revision. Treat **`ref`** as the branch or tag name only — **do not** re-resolve a moving branch (e.g. `main`) at update time and treat that as the baseline. If **`commit`** is missing, use **`computedHash`** (project) with the [lock-file content hash rules](https://github.com/vercel-labs/skills#lock-file-content-hash) only as a hint — still run a **full directory comparison** before updates; for user-wide GitHub skills, **`skillFolderHash`** is a **Git tree SHA** (not a content digest) — use it as the baseline tree or **ask the user to confirm** the install commit. Manual installs may record **`contentHash`** the same way as project **`computedHash`**. Typical project paths include `.agents/skills/search-first-bad-commit/`, `.cursor/skills/search-first-bad-commit/`, `.claude/skills/search-first-bad-commit/`, and `.codex/skills/search-first-bad-commit/` — exact path depends on the host.
2. Confirm these exist:
   - `SKILL.md`
   - `references/build.react-native.md`
   - `references/build.native-ios.md`
   - `references/build.native-android.md`
   - `references/device.ios.md`
   - `references/device.android.md`
   - `references/project-profile.md`
   - `references/repro-flow.md`
3. **Report to the user:** absolute path of the installed skill and that all reference files are present.
4. **When the lock omits `commit`**, record the verified source SHA once so the first update can compare the full tree (step **Updating §2**) without asking for a baseline:
   - **Do not** treat a lock-hash match or a shallow clone at the lock **`ref`** alone as proof of **`resolvedCommit`**. If the skill was installed from a moving branch (e.g. `main`), a later upstream commit can change the skill while the lock **`computedHash`** / **`skillFolderHash`** still matches what is on disk — recording that newer checkout would give the next update a false baseline.
   - **Candidate commit:** narrow with the lock hash (project **`computedHash`** / global **`skillFolderHash`** per Skills CLI rules), an immutable lock **`ref`** (release tag), or **`git rev-list`** over recent commits on the lock branch that touch `skills/search-first-bad-commit`. Hash agreement is only a filter.
   - **Verify before recording:** for each candidate SHA, materialize `skills/search-first-bad-commit` at that commit and run a **full directory comparison** (`diff -rq`) against the installed directory from step 1. When the lock supplies **`computedHash`** or **`skillFolderHash`**, also require **lock-hash agreement** for that candidate — a full-tree match alone is **not** enough (a locally edited install can match a later upstream commit while the lock still names the original revision). Record **`resolvedCommit`** only when exactly one candidate passes **both** checks (or the user confirms among equals). If a **pinned release tag** (`LOCK_REF` like `v0.1.0`) fails verification, **leave the revision unresolved** — do not search other commits. If no candidate qualifies, **omit `resolvedCommit`** from **`.search-first-bad-commit-install.json`** until the baseline is established.
   - Write or update **`.search-first-bad-commit-install.json`** next to the lock (project root or CLI global state) with **`"installer": "skills-cli"`**, **`destination`** (absolute path), **`scope`** (`project` or `global`), **`source`**: `kot331107/ariadne-skills/skills/search-first-bad-commit`, and **`resolvedCommit`** when verification succeeded. Optionally set **`contentHash`** when the lock has **`computedHash`**.
   - After a successful **`skills update`**, if the lock still has no **`commit`**, refresh **`resolvedCommit`** (and **`contentHash`** / **`destination`** if they changed) using the same full-tree verification — never refresh from hash match or **`ref`** checkout alone.

### Host session notes (discovery)

- **Cursor:** Skills usually reload when files on disk change; if the skill does not appear in the skill list, start a **new chat/session** and try again.
- **Claude Code:** After install or Argent setup, a **new session** is often required for MCP tools and skills to show up.
- **Codex:** Same as above — if the skill is not listed, open a **new session** after install.

---

## Manual install

Use this path directly when a package runner is restricted or to recover from a failed CLI install. It uses Git and standard file operations. For Claude Code, run from the target project root with `DEST` as shown. For Cursor use `.cursor/skills/search-first-bad-commit`; for Codex use `.agents/skills/search-first-bad-commit`. For an explicitly requested user-wide Claude Code install, use `$HOME/.claude/skills/search-first-bad-commit` instead.

If shell access is unavailable, use the environment's approved repository and file tools to copy the whole skill directory from the resolved commit, verify the files in the destination, and record that commit as described below. If the permitted tools cannot copy the whole directory at a known commit, report the missing capability.

**1. Stage the complete skill from a resolved commit.** The example fetches `main`. For a requested tag, set `SOURCE_REF` to `refs/tags/<tag>`, or set it to the requested full commit SHA.

```bash
# Run in Bash from the target project root.
SOURCE_REF="refs/heads/main"
DEST="$(pwd -P)/.claude/skills/search-first-bad-commit"

REFS=(
  SKILL.md
  references/build.react-native.md
  references/build.native-ios.md
  references/build.native-android.md
  references/device.ios.md
  references/device.android.md
  references/project-profile.md
  references/repro-flow.md
)

# 1. Stage from the pinned Git tree (not from a working copy that may have local edits). Do not touch DEST yet.
mkdir -p "$(dirname "$DEST")" || { echo "Could not create skill parent directory"; exit 1; }
STAGED="$(mktemp -d "$(dirname "$DEST")/.search-first-bad-commit-stage.XXXXXX")" || { echo "Could not create staging directory"; exit 1; }
# Do not register an EXIT trap here — the shell may end before the user approves overwriting DEST.
TMP_REPO="$(mktemp -d)" || { rm -rf "$STAGED"; exit 1; }
if ! git init "$TMP_REPO" >/dev/null ||
   ! git -C "$TMP_REPO" fetch --depth 1 "https://github.com/kot331107/ariadne-skills.git" "$SOURCE_REF" ||
   ! PINNED_COMMIT="$(git -C "$TMP_REPO" rev-parse --verify 'FETCH_HEAD^{commit}')"; then
  rm -rf "$STAGED" "$TMP_REPO"
  echo "Could not resolve and fetch $SOURCE_REF"
  exit 1
fi
if ! git -C "$TMP_REPO" archive -o "$TMP_REPO/skill.tar" "$PINNED_COMMIT" skills/search-first-bad-commit ||
   ! tar -xf "$TMP_REPO/skill.tar" -C "$STAGED" --strip-components=2; then
  rm -rf "$STAGED" "$TMP_REPO"
  echo "Staging from pinned tree failed; existing install untouched"
  exit 1
fi
rm -rf "$TMP_REPO"
for f in "${REFS[@]}"; do
  test -f "$STAGED/$f" || { rm -rf "$STAGED"; echo "Missing in staged source: $f"; exit 1; }
done
printf 'STAGED=%q\nDEST=%q\nPINNED_COMMIT=%s\n' "$STAGED" "$DEST" "$PINNED_COMMIT"
```

**2. Install from the verified staging tree.** Reuse `DEST`, `STAGED`, and `PINNED_COMMIT` from step 1. If shell variables do not persist between tool calls, set them from the printed values. If the destination already exists, report it. For a requested update, go to [Manual updates](#manual-updates).

```bash
if [ -e "$DEST" ] || [ -L "$DEST" ]; then
  echo "Destination already exists. For a requested update, use Manual updates."
  exit 1
fi
mv "$STAGED" "$DEST" || exit 1
```

Verify `SKILL.md` and the seven reference files listed in step 1 directly in `DEST`, write the source record below, and report the absolute destination and commit. In Claude Code, check for `/search-first-bad-commit` in the `/` menu. Start a new session in the target project if it does not appear.

### Manual updates

1. Read `.search-first-bad-commit-install.json` and match its `installer` (`manual`), `source`, `scope`, and `destination` to the copy being updated. Use the recorded absolute `destination` as `DEST`. If the record is missing, conflicts with the installed copy, or lacks a trusted `resolvedCommit`, ask the user to confirm the path, scope, and original commit before replacing the directory. If the baseline still cannot be fetched or compared, stop and report the block.
2. Run **Manual install** step 1 with `SOURCE_REF` set to the recorded `resolvedCommit`. Keep the resulting `STAGED` as `BASELINE_DIR`. Then use the comparison below. A clean match lets you proceed without further approval. If files differ, show the changed paths and proceed only if the user has authorized discarding them. If the comparison fails, stop and report the error. Remove the temporary baseline once the comparison is complete.

```bash
# BASELINE_DIR is the verified stage of the recorded installed commit.
if [ ! -d "$BASELINE_DIR" ] || [ ! -d "$DEST" ]; then
  echo "Could not compare: baseline or installed directory is missing"
  exit 2
fi
links="$(find "$DEST" -type l -print)" || exit 2
if [ -n "$links" ]; then
  printf 'Installed symlinks require approval before replacement:\n%s\n' "$links"
  exit 1
fi
diff -rq "$BASELINE_DIR" "$DEST"
```

`diff` exits with `0` for a clean match, `1` for differences, and a higher status for errors. If the check finds symlinks, inspect those paths and compare any readable targets to the baseline before asking for approval. Stop if the contents cannot be compared.

3. Run **Manual install** step 1 again with the same `DEST` and the desired tag, SHA, or `refs/heads/main` (the default). Reuse the new `STAGED` and `PINNED_COMMIT` below. If files changed after comparison, repeat step 2 before replacing them.

Move the current copy to a sibling backup, then put the staged tree in place.

```bash
if [ ! -d "$STAGED" ] || [ ! -d "$DEST" ]; then
  echo "Could not update: staged or installed directory is missing"
  exit 1
fi
BACKUP_DIR="$(mktemp -d "$(dirname "$DEST")/.search-first-bad-commit-backup.XXXXXX")" || exit 1
BACKUP_TREE="$BACKUP_DIR/search-first-bad-commit"
if ! mv "$DEST" "$BACKUP_TREE"; then
  rmdir "$BACKUP_DIR"
  echo "Could not move the installed directory aside"
  exit 1
fi
if ! mv "$STAGED" "$DEST"; then
  if [ ! -e "$DEST" ] && [ ! -L "$DEST" ] && mv "$BACKUP_TREE" "$DEST"; then
    rmdir "$BACKUP_DIR"
    echo "Update failed; previous copy restored"
  else
    printf 'Update failed; previous copy is at %s\n' "$BACKUP_TREE"
  fi
  exit 1
fi
printf 'BACKUP_DIR=%q\n' "$BACKUP_DIR"
```

4. Verify `SKILL.md` and all seven reference files in `DEST`. Write an updated source record to a temporary sibling file and rename it over the old record after verification. Use the new `PINNED_COMMIT`, keep the same scope and destination, and recompute `contentHash` if you retain it. If verification or saving the record fails, restore the previous tree from the backup, or report the backup path if restoration fails. On success, remove the backup and report the absolute installed path and new commit. If Claude Code has already loaded the older skill, start a new session to pick up the update.

If shell access is unavailable, use approved repository and file tools for the same full-directory comparison and replacement. Use an archive at the exact commit or Git staging for each tree. Stop if the available tools cannot verify the full baseline or safely replace the directory.

### Record the source (manual install and CLI without `commit`)

The Skills CLI lockfiles do **not** always record on-disk destination, scope, or a resolved **`commit`** (project installs from a moving branch may leave only **`computedHash`**). Do **not** invent CLI lock entries when the CLI did not install the skill.

Write **`.search-first-bad-commit-install.json`** next to the project root **`skills-lock.json`** (project scope) or next to **`.skill-lock.json`** in the CLI global state directory (user-wide). Use **`"installer": "manual"`** for manual installs and **`"installer": "skills-cli"`** when supplementing a CLI lock that omits **`commit`** (see **Verify after install** step 4). Shape:

```json
{
  "installer": "manual",
  "skill": "search-first-bad-commit",
  "destination": "/absolute/path/to/.../search-first-bad-commit",
  "scope": "project",
  "source": "kot331107/ariadne-skills/skills/search-first-bad-commit",
  "resolvedCommit": "full40charsha..."
}
```

Set **`scope`** to `project` or `global`, **`destination`** to the absolute installed path, and **`resolvedCommit`** to the full SHA you copied (resolve `main` or a tag before copying). Optionally add **`contentHash`** using the same [content-hash rules](https://github.com/vercel-labs/skills#lock-file-content-hash) as CLI **`computedHash`** / **`skillFolderHash`**, so updates can verify the tree when a lock entry has **`ref`** but no **`commit`**. Write this file **only after** a manual install or update has succeeded on disk. After a successful manual **update**, refresh **`resolvedCommit`** (and **`contentHash`** / **`destination`** if they changed).

---

## Updating

When the user asks to update `search-first-bad-commit`, use [Manual updates](#manual-updates) for a matching manual source record. For a Skills CLI install, use the steps below.

### 1. Locate the installed copy

- **Skills CLI install:** read **`skills-lock.json`** (project) or **`.skill-lock.json`** (user-wide). List paths with **`npx --yes skills@latest list`** (project) or **`npx --yes skills@latest list --global`** (user-wide). Read **`commit`** from the lock entry for `search-first-bad-commit` (`skillPath` is the upstream path; **`ref`** is branch/tag). When **`commit`** is absent, use **`resolvedCommit`** from **`.search-first-bad-commit-install.json`** with **`"installer": "skills-cli"`** (written at install — **Verify after install** step 4). Note **`computedHash`** (project) or **`skillFolderHash`** (user-wide) for verification. Do **not** treat a freshly resolved moving **`ref`** as the installed revision; verify the on-disk tree against the recorded **`resolvedCommit`** or hash field before comparing or replacing.
**Resolve conflicting records before choosing an updater.** Match metadata to the **actual installed path and scope** (`--project` vs `--global`). If both a CLI lock entry and **`.search-first-bad-commit-install.json`** exist, prefer the record whose **`destination`** matches the copy you will update; when updating manually, use the record with **`"installer": "manual"`**. If the CLI lock lists the skill but **no directory exists at the paths `update` would refresh**, treat that lock row as **stale** — do not run **`skills update`** using its **`commit`** until the user repairs or removes the lock entry; restore via manual install at the real **`destination`** if needed. Do not compare or replace using a **`commit`** (or hash) from a record that does not describe the on-disk copy.

If there is no CLI lock entry and no manual record, search the project for `search-first-bad-commit/SKILL.md` under known skill roots (`.agents/skills/`, `.cursor/skills/`, `.claude/skills/`, `.codex/skills/`, etc.) and ask the user to confirm scope, path, and baseline commit before changing files.

### 2. Check for local edits

Before overwriting, compare the **entire installed skill directory** at **every path the update will replace** to the **tree at the recorded installed commit** (lock **`commit`** or manual **`resolvedCommit`**), not to `main`. Skills CLI copy-mode installs may place the skill in more than one agent directory; **`list` shows one path per skill and scope**, but **`update` refreshes each existing copy**. Discover every on-disk copy the updater will touch and run the comparison below for **each distinct directory** before approving an update:

- **`--project`:** under project skill roots (`.agents/skills/`, `.cursor/skills/`, `.claude/skills/`, `.codex/skills/`, etc.) and paths implied by **`skills-lock.json`** / **`list`**.
- **`--global`:** under **user-wide** agent skill roots the CLI uses when refreshing global installs (for example `~/.agents/skills/`, `~/.cursor/skills/`, `~/.claude/skills/`, `~/.codex/skills/` when present), not only the single path shown by **`list --global`**. Copy-mode global installs can leave the skill in multiple host directories; **`skills update --global` refreshes each copy that already exists**.

Establish **`INSTALLED_COMMIT`** from lock **`commit`** or manual **`resolvedCommit`**. Read **`LOCK_HASH`** from the lock entry — **`computedHash`** in **`skills-lock.json`** (project) or **`skillFolderHash`** in **`.skill-lock.json`** (user-wide) — or from manual **`contentHash`**.

- **Project `computedHash` / manual `contentHash`:** a SHA-256 digest of skill files per the [Skills CLI content-hash rules](https://github.com/vercel-labs/skills#lock-file-content-hash) (some paths such as `metadata.json` are excluded). A matching digest does **not** prove the on-disk tree is identical — always follow with a **full directory comparison** when **`commit`** is absent.
- **Global `skillFolderHash` for a GitHub skill:** a **Git tree object SHA** for the installed skill folder ([global lock](https://github.com/vercel-labs/skills/blob/5a6667828c196eb777dd1dc55189464b6f08a333/src/lock/global.ts)), **not** a content digest. **Do not** run the content-hash procedure against it. When **`commit`** is missing, treat **`skillFolderHash`** as the upstream baseline tree and `diff -rq` the installed copy against that tree, or **ask the user to confirm** the original install commit when you cannot materialize that tree.

When **`commit`** is missing, **do not** guess a SHA. For project locks, you may resolve an immutable lock **`ref`** (release tag) to a commit for the full comparison; for a moving branch or when the baseline cannot be established, **ask the user to confirm** **`INSTALLED_COMMIT`** before replacing anything.

```bash
# Repeat for each INSTALLED_DIR the CLI will update for this scope (--project or --global).
INSTALLED_DIR=".cursor/skills/search-first-bad-commit"
SCOPE="project"                          # project or global (matches original install)
INSTALLED_COMMIT="abcdef1234567890..."   # lock commit or manual resolvedCommit when present
LOCK_REF=""                              # lock ref (tag/branch) when commit is absent
LOCK_HASH=""                             # computedHash (project), skillFolderHash (global), or manual contentHash

compare_skill_dir() {
  local upstream_dir="$1"
  set +e
  diff -rq "$upstream_dir" "$INSTALLED_DIR"
  local status=$?
  set -e
  if [ "$status" -eq 0 ]; then
    echo "Clean full-tree match for $INSTALLED_DIR"
  elif [ "$status" -eq 1 ]; then
    echo "Differences vs baseline in $INSTALLED_DIR — ask before overwriting."
  else
    echo "Comparison failed — do not replace the install."
    exit 1
  fi
}

TMP_UPSTREAM="$(mktemp -d)"
trap 'rm -rf "$TMP_UPSTREAM"' EXIT

if [ -n "$INSTALLED_COMMIT" ]; then
  git clone "https://github.com/kot331107/ariadne-skills.git" "$TMP_UPSTREAM/repo" || { echo "Comparison failed: could not clone"; exit 1; }
  git -C "$TMP_UPSTREAM/repo" fetch --depth 1 origin "$INSTALLED_COMMIT" || { echo "Comparison failed: could not fetch $INSTALLED_COMMIT"; exit 1; }
  git -C "$TMP_UPSTREAM/repo" checkout "$INSTALLED_COMMIT" || { echo "Comparison failed: could not checkout $INSTALLED_COMMIT"; exit 1; }
  compare_skill_dir "$TMP_UPSTREAM/repo/skills/search-first-bad-commit"
elif [ "$SCOPE" = "global" ] && [ -n "$LOCK_HASH" ]; then
  git clone "https://github.com/kot331107/ariadne-skills.git" "$TMP_UPSTREAM/repo" || { echo "Comparison failed: could not clone"; exit 1; }
  BASELINE="$(mktemp -d)"
  if ! git -C "$TMP_UPSTREAM/repo" archive "$LOCK_HASH" | tar -x -C "$BASELINE"; then
    echo "Could not materialize global skillFolderHash baseline — ask the user to confirm INSTALLED_COMMIT"
    exit 1
  fi
  compare_skill_dir "$BASELINE"
  rm -rf "$BASELINE"
elif [ -n "$LOCK_HASH" ]; then
  # Project computedHash (or manual contentHash) without commit — digest match is not enough for approval.
  # Resolve LOCK_REF when it is an immutable tag; otherwise ask for INSTALLED_COMMIT.
  if [ -z "$INSTALLED_COMMIT" ] && [ -n "$LOCK_REF" ]; then
    if [ ! -d "$TMP_UPSTREAM/repo" ]; then
      git clone "https://github.com/kot331107/ariadne-skills.git" "$TMP_UPSTREAM/repo" || { echo "Comparison failed: could not clone"; exit 1; }
    fi
    if git -C "$TMP_UPSTREAM/repo" ls-remote --exit-code --tags origin "refs/tags/$LOCK_REF" >/dev/null 2>&1; then
      git -C "$TMP_UPSTREAM/repo" fetch --depth 1 origin "refs/tags/$LOCK_REF" || { echo "Comparison failed: could not fetch tag $LOCK_REF"; exit 1; }
      INSTALLED_COMMIT="$(git -C "$TMP_UPSTREAM/repo" rev-parse FETCH_HEAD^{commit})"
    fi
  fi
  if [ -z "$INSTALLED_COMMIT" ]; then
    echo "Need INSTALLED_COMMIT or an immutable tag ref for a full-tree baseline — ask before overwriting"
    exit 1
  fi
  if [ ! -d "$TMP_UPSTREAM/repo" ]; then
    git clone "https://github.com/kot331107/ariadne-skills.git" "$TMP_UPSTREAM/repo" || { echo "Comparison failed: could not clone"; exit 1; }
  fi
  git -C "$TMP_UPSTREAM/repo" fetch --depth 1 origin "$INSTALLED_COMMIT" || { echo "Comparison failed: could not fetch $INSTALLED_COMMIT"; exit 1; }
  git -C "$TMP_UPSTREAM/repo" checkout "$INSTALLED_COMMIT" || { echo "Comparison failed: could not checkout $INSTALLED_COMMIT"; exit 1; }
  compare_skill_dir "$TMP_UPSTREAM/repo/skills/search-first-bad-commit"
else
  echo "Need INSTALLED_COMMIT, global skillFolderHash, or project computedHash — cannot compare"
  exit 1
fi

rm -rf "$TMP_UPSTREAM"
trap - EXIT
```

If you cannot use `git` but have **`INSTALLED_COMMIT`**, fetch an archive of the repo at that SHA and run `diff -rq` the same way for each copy. **Do not** proceed with replacement unless checkout/archive at the confirmed baseline succeeds **and** every copy passes the **full directory** check (or differences were approved). A content-hash match alone never authorizes overwrite when **`commit`** was not recorded.

If **any** copy differs and the user did not ask to discard changes, **list the changed paths**, show a short summary, and **ask whether to overwrite**. Do not replace files until they confirm.

### 3. Update with the same scope as install

Use the **same installer** as the original install (Skills CLI), keeping project vs global scope:

```bash
# Project scope (default)
npx --yes skills@latest update search-first-bad-commit --project

# User-wide (only if the skill was installed with --global)
npx --yes skills@latest update search-first-bad-commit --global
```

If the lock still omits **`commit`** after **`skills update`**, refresh **`resolvedCommit`** in **`.search-first-bad-commit-install.json`** (**Verify after install** step 4).

### 4. Verify and report

Repeat the **Verify after install** checks (all `references/` files present). Report:

- Installed path
- **Version or source commit** from `skills-lock.json` / `.skill-lock.json` (`commit`), from **`.search-first-bad-commit-install.json`** (`resolvedCommit`), or the git ref you updated to (e.g. tag `v0.1.0` or full SHA)

Remind the user that a **new session** may be needed for the host to pick up changes.

### 5. Move a tag-pinned install to a newer release

If the skill was installed from a **release tag** (CLI lock **`ref`** is something like `v0.1.0`, not a moving branch), **`skills update` reuses that recorded tag** — it does not automatically jump to a newer GitHub release. When the user wants a **newer release tag** (see [GitHub Releases](https://github.com/kot331107/ariadne-skills/releases)):

1. Complete **§2 Check for local edits** against the **currently installed commit** (from lock **`commit`** or manual **`resolvedCommit`**). Record **every on-disk copy** the reinstall will refresh: agent host paths (`.cursor/skills/` → `cursor`, `.claude/skills/` → `claude-code`, `.codex/skills/` → `codex`) and, separately, whether **`.agents/skills/`** holds a shared canonical tree. For **copy vs symlink mode**, classify only **agent host destinations** from step 1 — a physical **`.agents/skills/search-first-bad-commit`** directory that backs symlinks under `.cursor/skills/` (etc.) is not an agent copy; do not treat it as “physical copy mode” for CLI flags.
2. After the user approves any overwrites (or when every copy is clean), **reinstall from the chosen newer tag** with the **same scope** and **same copy/symlink mode per agent host** as the preflight — do not rely on interactive agent selection. Split preflight targets into **symlink-mode** hosts (agent path is a symlink) and **copy-mode** hosts (agent path is a real directory); run **one `skills add` per group** so a mixed project keeps Cursor on symlinks and Claude Code (or others) on standalone copies. Pass one `--agent <slug>` per host in that group. Add **`--copy`** only for a group whose agent host paths are all real directories (omit **`--copy`** for symlink hosts, even if **`.agents/skills/`** is a physical directory). Repeat **Verify after install** for **each** updated path. When **`list`** shows the skill only under **`.agents/skills/search-first-bad-commit`** and there is **no** agent host path (`.cursor/skills/`, `.claude/skills/`, `.codex/skills/`, etc.) to classify, the symlink/copy groups are empty — run **one** reinstall for the canonical layout (no **`--copy`**, no per-host **`--agent`** split derived from **`.agents/skills/`**):

```bash
# Project scope (default) — replace NEW_TAG; use # ref syntax (or a /tree/NEW_TAG/... GitHub URL).
# Canonical .agents/skills-only install (list path is .agents/skills/...; no host-specific copy):
# npx --yes skills@latest add kot331107/ariadne-skills/skills/search-first-bad-commit#NEW_TAG --project

# Mixed symlink + copy: run separate commands (example: Cursor symlink, Claude Code copy).
npx --yes skills@latest add kot331107/ariadne-skills/skills/search-first-bad-commit#NEW_TAG --project --agent cursor
npx --yes skills@latest add kot331107/ariadne-skills/skills/search-first-bad-commit#NEW_TAG --project --agent claude-code --copy

# All symlink-mode agent hosts only (omit --copy):
# npx --yes skills@latest add kot331107/ariadne-skills/skills/search-first-bad-commit#NEW_TAG --project --agent cursor --agent codex

# All copy-mode agent hosts only:
# npx --yes skills@latest add kot331107/ariadne-skills/skills/search-first-bad-commit#NEW_TAG --project --agent claude-code --agent codex --copy

# User-wide — only if the skill was installed with --global; same split per group
# npx --yes skills@latest add ...#NEW_TAG --global --agent cursor
# npx --yes skills@latest add ...#NEW_TAG --global --agent claude-code --copy
```

---

## Verification notes (authoring run)

Record for maintainers what was exercised when this install guide was written. Re-run the README prompts from a clean project on each host before claiming full support.

| Host | Clean-project install exercised | Skill + `references/` discoverable | Reload / new session |
| --- | --- | --- | --- |
| **Cursor** | Not end-to-end in the authoring run (no disposable project + installer run in CI) | Source tree in-repo verified: `SKILL.md` + 7 files under `references/` | New chat if skill list stale (see above) |
| **Codex** | Not exercised | Not exercised | New session after install (expected) |
| **Claude Code** | Not exercised | Not exercised | New session after install / Argent MCP setup (expected) |

**Blocked until exercised on each host:** paste README install/update prompts into a clean repo, run through this guide, confirm the agent lists `search-first-bad-commit` and can read `references/` from the installed path.
