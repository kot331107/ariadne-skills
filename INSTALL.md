# Installing `search-first-bad-commit`

You are installing the **`search-first-bad-commit`** skill from [kot331107/ariadne-skills](https://github.com/kot331107/ariadne-skills) into the user’s project (or user-wide if they ask). Install the **entire** skill directory: `SKILL.md` and everything under `references/`.

**Source (canonical):** `https://github.com/kot331107/ariadne-skills/tree/main/skills/search-first-bad-commit`

**Skill name:** `search-first-bad-commit`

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

From the **project root** (or explain which directory you are using):

```bash
npx --yes skills@latest add kot331107/ariadne-skills/skills/search-first-bad-commit --project
```

For **user-wide** install (only when requested):

```bash
npx --yes skills@latest add kot331107/ariadne-skills/skills/search-first-bad-commit --global
```

If the CLI is unavailable or fails, use the manual install below and still record source (see **Record the source**). If the CLI succeeds but the lock has no **`commit`**, still complete **Verify after install** step 4.

### Verify after install

1. Resolve the on-disk directory from the CLI listing (paths only — **`skills list` does not report commit**):
   - **Project scope:** `npx --yes skills@latest list --project`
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

```bash
# Example: verify installed copy before writing resolvedCommit (step 4).
INSTALLED_DIR="/absolute/path/from/list"   # installed skill directory
SCOPE="project"                           # project or global (matches lock scope)
LOCK_HASH=""                              # computedHash or skillFolderHash from lock
LOCK_REF="main"                           # lock ref; use an immutable tag when present
CANDIDATE_COMMIT=""                       # set only after full-tree + lock-hash verification

TMP_VERIFY="$(mktemp -d)"
trap 'rm -rf "$TMP_VERIFY"' EXIT
git clone --depth 50 "https://github.com/kot331107/ariadne-skills.git" "$TMP_VERIFY/repo" || { echo "Could not clone for verification"; exit 1; }

skill_tree_matches_lock_hash() {
  local dir="$1"
  [ -z "$LOCK_HASH" ] && return 0
  if [ "$SCOPE" = "global" ]; then
    return 1   # global lock uses skillFolderHash (Git tree SHA); checked per commit in lock_hash_agrees
  fi
  # Project computedHash — recompute on $dir using Skills CLI content-hash rules (see step 4 prose).
  local digest
  digest="$(npx --yes skills@latest lock hash --path "$dir" 2>/dev/null | tr -d '[:space:]')" || return 1
  [ "$digest" = "$LOCK_HASH" ]
}

lock_hash_agrees() {
  local sha="$1"
  local upstream="$TMP_VERIFY/repo/skills/search-first-bad-commit"
  [ -z "$LOCK_HASH" ] && return 0
  if [ "$SCOPE" = "global" ]; then
    local tree_sha
    tree_sha="$(git -C "$TMP_VERIFY/repo" rev-parse "$sha:skills/search-first-bad-commit" 2>/dev/null)" || return 1
    [ "$tree_sha" = "$LOCK_HASH" ]
  else
    skill_tree_matches_lock_hash "$upstream" && skill_tree_matches_lock_hash "$INSTALLED_DIR"
  fi
}

try_candidate() {
  local sha="$1"
  local upstream="$TMP_VERIFY/checkout"
  rm -rf "$upstream"
  git -C "$TMP_VERIFY/repo" fetch --depth 1 origin "$sha" || return 1
  git -C "$TMP_VERIFY/repo" checkout --detach FETCH_HEAD || return 1
  upstream="$TMP_VERIFY/repo/skills/search-first-bad-commit"
  diff -rq "$upstream" "$INSTALLED_DIR" >/dev/null 2>&1 || return 1
  lock_hash_agrees "$sha"
}

lock_ref_is_tag() {
  [ -n "$LOCK_REF" ] && git -C "$TMP_VERIFY/repo" ls-remote --exit-code --tags origin "refs/tags/$LOCK_REF" >/dev/null 2>&1
}

# Pinned tag (with or without a v prefix): resolve to commit SHA, verify once; do not fall back to other commits.
if lock_ref_is_tag; then
  git -C "$TMP_VERIFY/repo" fetch --depth 1 origin "refs/tags/$LOCK_REF" || { echo "Could not fetch tag $LOCK_REF"; exit 1; }
  CANDIDATE_COMMIT="$(git -C "$TMP_VERIFY/repo" rev-parse FETCH_HEAD^{commit})"
  if try_candidate "$CANDIDATE_COMMIT"; then
    echo "resolvedCommit=$CANDIDATE_COMMIT"
  else
    echo "Tag $LOCK_REF did not verify against installed tree and lock — do not write resolvedCommit"
    exit 1
  fi
fi

MATCH_COUNT=0
if [ -z "$CANDIDATE_COMMIT" ] && [ -n "$LOCK_REF" ] && ! lock_ref_is_tag; then
  git -C "$TMP_VERIFY/repo" fetch --depth 50 origin "$LOCK_REF" || true
  while IFS= read -r sha; do
  [ -z "$sha" ] && continue
  if try_candidate "$sha"; then
    CANDIDATE_COMMIT="$sha"
    MATCH_COUNT=$((MATCH_COUNT + 1))
    [ "$MATCH_COUNT" -gt 1 ] && break
  fi
  done < <(git -C "$TMP_VERIFY/repo" rev-list FETCH_HEAD -- skills/search-first-bad-commit)
  if [ "$MATCH_COUNT" -eq 1 ]; then
    echo "resolvedCommit=$CANDIDATE_COMMIT"
  else
    CANDIDATE_COMMIT=""
  fi
fi
# If still empty: enumerate commits matching LOCK_HASH (CLI rules), try_candidate each; require a unique clean match.

if [ -z "$CANDIDATE_COMMIT" ]; then
  echo "Could not verify installed tree against upstream — do not write resolvedCommit yet"
  exit 1
fi
rm -rf "$TMP_VERIFY"
trap - EXIT
```

### Host session notes (discovery)

- **Cursor:** Skills usually reload when files on disk change; if the skill does not appear in the skill list, start a **new chat/session** and try again.
- **Claude Code:** After install or Argent setup, a **new session** is often required for MCP tools and skills to show up.
- **Codex:** Same as above — if the skill is not listed, open a **new session** after install.

---

## Manual install (fallback)

Use this only if the Skills CLI cannot run. Copy from the repo at the commit or tag the user wants (default: resolve `main` to a full SHA — see **Record the source**).

```bash
# From the project root; adjust DEST for the host’s skills directory.
PINNED_COMMIT="full40charsha..."              # resolve main or the user’s tag to a SHA before staging
DEST=".cursor/skills/search-first-bad-commit" # example; use the path your host documents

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
TMP_REPO="$(mktemp -d)"
git init "$TMP_REPO" >/dev/null
git -C "$TMP_REPO" remote add origin "https://github.com/kot331107/ariadne-skills.git"
git -C "$TMP_REPO" fetch --depth 1 origin "$PINNED_COMMIT" || { rm -rf "$STAGED" "$TMP_REPO"; echo "Could not fetch $PINNED_COMMIT"; exit 1; }
if ! git -C "$TMP_REPO" archive "$PINNED_COMMIT" skills/search-first-bad-commit | tar -x -C "$STAGED" --strip-components=2; then
  rm -rf "$STAGED" "$TMP_REPO"
  echo "Staging from pinned tree failed; existing install untouched"
  exit 1
fi
rm -rf "$TMP_REPO"
for f in "${REFS[@]}"; do
  test -f "$STAGED/$f" || { echo "Missing in staged source: $f"; exit 1; }
done
# If you must reuse an existing clone directory instead of the clone above, diff the full STAGED tree
# against `git -C that-clone archive $PINNED_COMMIT skills/search-first-bad-commit` before approving install.
echo "Staged and verified at: $STAGED (tree at $PINNED_COMMIT)"
```

**2. If `DEST` already exists** (including a **dangling symlink** at that path), compare the full tree at `DEST` to the recorded revision (**Updating §2**) and **ask before overwriting**. Do not run the replacement block below until the user approves (skip the comparison only when `DEST` is absent and not a symlink).

**3. After approval (or when `DEST` is absent)**, replace `DEST` only from the verified staging tree. Reuse the same `DEST` and `STAGED` values from step 1 (same shell session, or **re-run the stage-and-verify block** with the same pinned source if this is a new shell). Keep the previous tree as a sibling backup until the move into place succeeds.

```bash
NEW_DEST="$(mktemp -d "$(dirname "$DEST")/.search-first-bad-commit-new.XXXXXX")"
cp -R "$STAGED/." "$NEW_DEST/" || { rm -rf "$NEW_DEST"; echo "Install failed; existing copy preserved"; exit 1; }
BACKUP_DIR=""
BACKUP_TREE=""
if [ -e "$DEST" ] || [ -L "$DEST" ]; then
  BACKUP_DIR="$(mktemp -d "$(dirname "$DEST")/.search-first-bad-commit-backup.XXXXXX")"
  BACKUP_TREE="$BACKUP_DIR/search-first-bad-commit"
  mv "$DEST" "$BACKUP_TREE" || { rm -rf "$NEW_DEST" "$BACKUP_DIR"; echo "Could not move existing install aside; aborting"; exit 1; }
fi
if ! mv "$NEW_DEST" "$DEST"; then
  RESTORED=0
  if [ -n "$BACKUP_TREE" ] && { [ -e "$BACKUP_TREE" ] || [ -L "$BACKUP_TREE" ]; }; then
    if mv "$BACKUP_TREE" "$DEST"; then
      RESTORED=1
      [ -n "$BACKUP_DIR" ] && rm -rf "$BACKUP_DIR"
    fi
  fi
  rm -rf "$NEW_DEST"
  if [ "$RESTORED" -eq 1 ]; then
    echo "Install failed; previous copy restored"
  else
  if [ -n "$BACKUP_DIR" ] && [ -d "$BACKUP_DIR" ]; then
    echo "Install failed; could not restore previous copy — backup left at: $BACKUP_DIR"
  else
    echo "Install failed; previous copy could not be restored"
  fi
  fi
  exit 1
fi
[ -n "$BACKUP_DIR" ] && rm -rf "$BACKUP_DIR"
rm -rf "$STAGED"
# Write or refresh .search-first-bad-commit-install.json only after DEST is in place (Record the source).
```

To fetch without a persistent clone, resolve the tag or branch to **`PINNED_COMMIT`**, materialize `skills/search-first-bad-commit` at that SHA into **`STAGED`** (GitHub archive or shallow fetch — same full-tree source as step 1), confirm **`REFS`**, then install. Never copy from a checkout that is only “at” the SHA on disk without matching the **entire** staged directory to that Git tree. Use the same staging procedure for **manual updates** (never delete `DEST` before the staged tree passes verification).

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

Use this section when the user asks to **update** `search-first-bad-commit` (including via the README update prompt).

### 1. Locate the installed copy

- **Skills CLI install:** read **`skills-lock.json`** (project) or **`.skill-lock.json`** (user-wide). List paths with **`npx --yes skills@latest list --project`** (project) or **`npx --yes skills@latest list --global`** (user-wide). Read **`commit`** from the lock entry for `search-first-bad-commit` (`skillPath` is the upstream path; **`ref`** is branch/tag). When **`commit`** is absent, use **`resolvedCommit`** from **`.search-first-bad-commit-install.json`** with **`"installer": "skills-cli"`** (written at install — **Verify after install** step 4). Note **`computedHash`** (project) or **`skillFolderHash`** (user-wide) for verification. Do **not** treat a freshly resolved moving **`ref`** as the installed revision; verify the on-disk tree against the recorded **`resolvedCommit`** or hash field before comparing or replacing.
- **Manual install:** read **`.search-first-bad-commit-install.json`** (see **Record the source**) for **destination**, **scope**, **source**, and **`resolvedCommit`**.

**Resolve conflicting records before choosing an updater.** Match metadata to the **actual installed path and scope** (`--project` vs `--global`). If both a CLI lock entry and **`.search-first-bad-commit-install.json`** exist, prefer the record whose **`destination`** matches the copy you will update; when updating manually, use the record with **`"installer": "manual"`**. If the CLI lock lists the skill but **no directory exists at the paths `update` would refresh**, treat that lock row as **stale** — do not run **`skills update`** using its **`commit`** until the user repairs or removes the lock entry; restore via manual install at the real **`destination`** if needed. Do not compare or replace using a **`commit`** (or hash) from a record that does not describe the on-disk copy.

If there is no CLI lock entry and no manual record, search the project for `search-first-bad-commit/SKILL.md` under known skill roots (`.agents/skills/`, `.cursor/skills/`, `.claude/skills/`, `.codex/skills/`, etc.) and ask the user to confirm scope, path, and baseline commit before changing files.

### 2. Check for local edits

Before overwriting, compare the **entire installed skill directory** at **every path the update will replace** to the **tree at the recorded installed commit** (lock **`commit`** or manual **`resolvedCommit`**), not to `main`. Skills CLI copy-mode installs may place the skill in more than one agent directory; **`list` shows one path per skill and scope**, but **`update` refreshes each existing copy**. Discover every on-disk copy the updater will touch and run the comparison below for **each distinct directory** before approving an update:

- **`--project`:** under project skill roots (`.agents/skills/`, `.cursor/skills/`, `.claude/skills/`, `.codex/skills/`, etc.) and paths implied by **`skills-lock.json`** / **`list --project`**.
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

If the skill was installed manually, re-copy using the **stage-and-verify** procedure in **Manual install**, from the desired tag or commit (resolved to a SHA), but only after the user approves overwrites (step 2). Then **refresh `.search-first-bad-commit-install.json`** (`resolvedCommit`, `destination`, `scope`, `source`).

### 4. Verify and report

Repeat the **Verify after install** checks (all `references/` files present). Report:

- Installed path
- **Version or source commit** from `skills-lock.json` / `.skill-lock.json` (`commit`), from **`.search-first-bad-commit-install.json`** (`resolvedCommit`), or the git ref you updated to (e.g. tag `v0.1.0` or full SHA)

Remind the user that a **new session** may be needed for the host to pick up changes.

### 5. Move a tag-pinned install to a newer release

If the skill was installed from a **release tag** (CLI lock **`ref`** is something like `v0.1.0`, not a moving branch), **`skills update` reuses that recorded tag** — it does not automatically jump to a newer GitHub release. When the user wants a **newer release tag** (see [GitHub Releases](https://github.com/kot331107/ariadne-skills/releases)):

1. Complete **§2 Check for local edits** against the **currently installed commit** (from lock **`commit`** or manual **`resolvedCommit`**). Record **every on-disk copy** the reinstall will refresh: agent host paths (`.cursor/skills/` → `cursor`, `.claude/skills/` → `claude`, `.codex/skills/` → `codex`) and, separately, whether **`.agents/skills/`** holds a shared canonical tree. For **copy vs symlink mode**, classify only **agent host destinations** from step 1 — a physical **`.agents/skills/search-first-bad-commit`** directory that backs symlinks under `.cursor/skills/` (etc.) is not an agent copy; do not treat it as “physical copy mode” for CLI flags.
2. After the user approves any overwrites (or when every copy is clean), **reinstall from the chosen newer tag** with the **same scope** and **same copy/symlink mode per agent host** as the preflight — do not rely on interactive agent selection. Split preflight targets into **symlink-mode** hosts (agent path is a symlink) and **copy-mode** hosts (agent path is a real directory); run **one `skills add` per group** so a mixed project keeps Cursor on symlinks and Claude Code (or others) on standalone copies. Pass one `--agent <slug>` per host in that group. Add **`--copy`** only for a group whose agent host paths are all real directories (omit **`--copy`** for symlink hosts, even if **`.agents/skills/`** is a physical directory). Repeat **Verify after install** for **each** updated path. When **`list`** shows the skill only under **`.agents/skills/search-first-bad-commit`** and there is **no** agent host path (`.cursor/skills/`, `.claude/skills/`, `.codex/skills/`, etc.) to classify, the symlink/copy groups are empty — run **one** reinstall for the canonical layout (no **`--copy`**, no per-host **`--agent`** split derived from **`.agents/skills/`**):

```bash
# Project scope (default) — replace NEW_TAG; use # ref syntax (or a /tree/NEW_TAG/... GitHub URL).
# Canonical .agents/skills-only install (list path is .agents/skills/...; no host-specific copy):
# npx --yes skills@latest add kot331107/ariadne-skills/skills/search-first-bad-commit#NEW_TAG --project

# Mixed symlink + copy: run separate commands (example: Cursor symlink, Claude Code copy).
npx --yes skills@latest add kot331107/ariadne-skills/skills/search-first-bad-commit#NEW_TAG --project --agent cursor
npx --yes skills@latest add kot331107/ariadne-skills/skills/search-first-bad-commit#NEW_TAG --project --agent claude --copy

# All symlink-mode agent hosts only (omit --copy):
# npx --yes skills@latest add kot331107/ariadne-skills/skills/search-first-bad-commit#NEW_TAG --project --agent cursor --agent codex

# All copy-mode agent hosts only:
# npx --yes skills@latest add kot331107/ariadne-skills/skills/search-first-bad-commit#NEW_TAG --project --agent claude --agent codex --copy

# User-wide — only if the skill was installed with --global; same split per group
# npx --yes skills@latest add ...#NEW_TAG --global --agent cursor
# npx --yes skills@latest add ...#NEW_TAG --global --agent claude --copy
```

For a **manual** tag-pinned install, fetch and stage the tree at **`NEW_TAG`** (resolved to a SHA), run the manual install steps **for each `DEST` from preflight**, then refresh **`.search-first-bad-commit-install.json`** with the new **`resolvedCommit`** (keep **`scope`** and **`destination`** unless the user asked to move the install).

---

## Verification notes (authoring run)

Record for maintainers what was exercised when this install guide was written. Re-run the README prompts from a clean project on each host before claiming full support.

| Host | Clean-project install exercised | Skill + `references/` discoverable | Reload / new session |
| --- | --- | --- | --- |
| **Cursor** | Not end-to-end in the authoring run (no disposable project + installer run in CI) | Source tree in-repo verified: `SKILL.md` + 7 files under `references/` | New chat if skill list stale (see above) |
| **Codex** | Not exercised | Not exercised | New session after install (expected) |
| **Claude Code** | Not exercised | Not exercised | New session after install / Argent MCP setup (expected) |

**Blocked until exercised on each host:** paste README install/update prompts into a clean repo, run through this guide, confirm the agent lists `search-first-bad-commit` and can read `references/` from the installed path.