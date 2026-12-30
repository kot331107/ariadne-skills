---
name: search-first-bad-commit
description: Find the commit that introduced a UI regression in a mobile app (React Native, Expo, Kotlin Multiplatform, or native iOS/Android) on an iOS simulator or Android emulator. Builds and tests older commits with Argent until one is good, then runs git bisect to pin down the first bad commit. Use when asked which commit broke something in the app, to bisect a UI regression, or to find the first bad commit.
metadata:
  version: "0.2.1"
---

# search-first-bad-commit

Find the first commit that introduced a UI regression. Argent drives the device. At each candidate commit the app is rebuilt only when needed, a recorded repro flow is replayed, and the result is judged against the user's criteria. Once a good commit is found, `git bisect` narrows it down.

**Scope:** React Native / Expo apps, Kotlin Multiplatform (Compose) apps with shared Kotlin and per-platform hosts, and native iOS / Android apps, on an iOS simulator or Android emulator. Not physical devices, other cross-platform frameworks, or other Argent targets. Shell snippets assume a macOS/Linux host (iOS builds need macOS). Needs git ≥ 2.29 (`git bisect --first-parent`), and an interactive session: the skill asks the user questions, so one-shot modes like `codex exec` won't work.

## How this skill is split

This file is the same for every project. Everything specific to a project type or platform lives in `references/` (next to this file): **read only the two files that match this run**:

| Project type | Build file |
|---|---|
| React Native / Expo | `references/build.react-native.md` |
| Kotlin Multiplatform (Compose) | `references/build.kmp.md` |
| Native iOS | `references/build.native-ios.md` |
| Native Android | `references/build.native-android.md` |
| Native app with some React Native screens | the native build file for the platform, plus the Metro parts of `build.react-native.md` |

| Platform | Device file |
|---|---|
| iOS simulator | `references/device.ios.md` |
| Android emulator | `references/device.android.md` |

Every build file has the same sections (*Values to resolve*, *Setup (once)*, *Per commit: what to redo*, *Build and install*, *Before Confirm*, *Screens to clear before replay*, *Traps*, *Extra inspection tools*), and every device file has the same sections too. When a step below names a section, use that section of this run's file.

Two more references apply to every run: `references/project-profile.md` (how to find the project's own setup) and `references/repro-flow.md` (how to record the flow).

## Ground rules (read first)

This loop runs many times, so these apply throughout (details in the sections below):
- **Your branch never moves.** Setup detaches HEAD, and every later move is a detached checkout (`git switch --detach <hash>` or `git bisect`), so a session that dies mid-run leaves the branch where it was.
- **Never discard changes; stash build dirt.** If a checkout or a `git bisect` command refuses because of local changes (e.g. a lockfile an install rewrote), run `git stash push -u -m "bisect: build dirt at <short_sha>"` and retry (`-u` also takes untracked files the build created; ignored ones like `node_modules` stay). Nothing is lost; the report lists these stashes. **With a worktree, discard it instead** (`git -C <worktree> restore --staged --worktree . && git -C <worktree> clean -fd`): the worktree is the run's own checkout, and stashes are shared with the user's checkout, where a `git stash pop` could pick up the run's dirt.
- **Never test a stale app.** Before every test the app is closed, any build has *exited successfully* on the chosen device, and the flow cold-starts the app.
- **Rebuild only what changed,** as the build file decides; otherwise keep the installed binary.
- **Use each commit's own setup, read from the project**: its install and build commands and tool versions, not HEAD's or a generic default. An old commit can fail with a newer toolchain or dependency manager.
- **Leave long-running helpers (a dev server, build daemons) and the device running between commits.** Restart them only when the build file says; boot the device only when it's gone.
- **With a worktree, everything runs in it.** Every git, install, build and dev-server command uses the worktree as its working directory. A dev server already running from another checkout serves that checkout's code, so it must be restarted from the worktree (build file: *Setup*); if the user won't allow that, the run can't use a worktree.

---

## Inputs (ask the user if not provided)

| Param | Meaning |
|---|---|
| **platform** | `android` or `ios` |
| **app** | Monorepo app name. Detect the buildable apps: if only one, use it silently; if several, list them and ask |
| **bad_commit** | Known-bad commit, tag, or build number (default: current HEAD) |
| **good_commit** | Optional known-good commit, tag, or build number, e.g. the last build the ticket says worked. Skips the backward search |
| **criteria** | Plain English: the steps to reproduce, what BAD looks like, what GOOD looks like |
| **home_screen_element** | Text of an element reliably visible once Home has loaded (e.g. `"Watch"`, `"Scores"`) |
| **app_state** | `keep` (suggest this): keep data between commits, so replays skip login and onboarding. `fresh`: wipe app data before every test, for bugs that may depend on stored data (first launch, cached state, a data migration); the flow must then log in if the bug needs it. When asking on iOS, tell the user that `fresh` also resets the simulator's whole keychain, so other apps' logins on it are lost |
| **workspace** | Always ask. `worktree`: the run gets its own checkout under `<run_dir>`, so the user's checkout and uncommitted work stay untouched and they can keep editing; costs a fresh dependency install, a cold first build, and the disk for both. Warn the user that secrets the build needs (`.env*`, Firebase and signing config) are theirs to put in the worktree; the agent doesn't copy them. `in-place`: faster start, but the user must not edit the code in this checkout until the run finishes, because the run keeps switching commits under it: edits would end up in the builds under test, or stashed away |
| **runs_per_commit** | Replays per commit (default 1; use 3 for intermittent bugs) |
| **max_steps** | Max backward steps before giving up (default 6, which reaches ~32 weeks back) |

Map build numbers to commits using the project's tags or the formula its build config uses (e.g. an offset + `git rev-list --count`), and show the user the mapping before starting.

---

## Run state: keep it in a file

A run can last hours and the conversation may get summarized along the way, so don't rely on context for anything the run needs. Every file the run writes lives in its own folder, **`<run_dir>`** under `/tmp/bisect/`, so runs can't collide. The state is **`<run_dir>/state.md`**:
- **Find an interrupted run first.** Look for `/tmp/bisect/*/state.md` whose `repo_root` is this repo and whose `phase` isn't `done`. If one exists, show it to the user and ask whether to resume it (keep using its `run_dir`), or to restore the repo from it (Finish) and start over.
- **Otherwise create** the folder and the state file before anything else, at the start of Prerequisites, with the inputs:
  ```bash
  mkdir -p /tmp/bisect && run_dir=$(mktemp -d "/tmp/bisect/${CLAUDE_CODE_SESSION_ID:-${CODEX_SESSION_ID:-run}}-XXXXXX")
  ```
  The agent's session id (Claude Code, then Codex) keeps the folder traceable to its session; `mktemp` makes it unique, even for two runs in one session. Create it once and write `run_dir` into the state, and never recompute it: a resumed run or a sub-agent has a different session id.
- **Snapshot the skill** right after creating the folder, before any checkout. If the skill lives in the repo under test, checkouts would swap it for an older version or delete it:
  ```bash
  cp -R "$(dirname "$(realpath <path to this SKILL.md>)")" "<run_dir>/skill"
  ```
  From then on read this file and its references only from there: every `references/…` path in this skill means `<run_dir>/skill/references/…`. Give sub-agents those paths too. A resumed run keeps using its snapshot.
- **Update** the state file right after every step that changes a value. Every "record" or "set" in this skill or its references means: write it to the state file.
- **Re-read** it before every decision (choosing the next commit, a bisect verdict, Finish) and whenever you're unsure where the run is.

```markdown
# bisect run state
run_dir:             # /tmp/bisect/<session-id>-XXXXXX/; every file the run writes goes here
repo_root:           # absolute path of the repo under test (the user's checkout)
worktree:            # absolute path of the run's own checkout (workspace = worktree); empty for in-place
inputs:              # platform, app, criteria, home_screen_element, app_state, workspace, runs_per_commit, max_steps
project_type:        # react-native | kmp | native-ios | native-android | native + react-native
build_file:          # <run_dir>/skill/references/build.<…>.md
device_file:         # <run_dir>/skill/references/device.<platform>.md
original_branch:     # "HEAD" if the run started detached
original_sha:
user_stash:          # hash of the stash the user made before the run (in-place); empty if none
start_commit:        # the bad commit the backward search measures from; never changes
bad_commit:          # current bad bound
good_commit:         # current good bound (empty until found)
phase:               # setup | backward | bisect | confirm | finish | done
device_id:
profile:             # resolved values, the files each came from, resolved_at (commit)
last_build:          # commit, build identity (if the build file has one), saved binary path
build_state:         # extra keys the build file asks you to keep
known_popups:        # screens that blocked a run, with how to dismiss them
## verdicts
| commit | date | verdict | rebuilt / reused / manual | note |
```

---

## Prerequisites

First create the state file (see Run state), or resume from an existing one.

### 0. Agent requirements
Check Argent's MCP tools (`mcp__argent__*` in Claude Code) are in your tool list. If not, ask the user whether to install Argent (`npm install -g @swmansion/argent@latest && argent init -y`, then restart the session so the tools load) or abort. Don't install unprompted.

**Full shell access** is also needed: the run writes git metadata, writes outside the repo (build and dependency caches), and uses the network (installs) and local ports and device tools. Check this before starting, not mid-run.

### 1. Clean working tree (in-place only)
Skip with `workspace = worktree`: the user's checkout is never touched.
```bash
git status --porcelain
```
If non-empty, stop and ask the user to commit or stash first (`git stash -u`). If they stash, record its hash (`git rev-parse stash@{0}`) as `user_stash`: the run's own stashes would push it down the list.

### 2. Work out the project type
Decide from the repo itself which row of the build-file table applies: for example, a `react-native` dependency means React Native / Expo; `kotlin("multiplatform")` (or an equivalent KMP plugin) with shared Kotlin source sets (`commonMain` and platform sets such as `androidMain` / `iosMain`) and a host for the selected **platform** means Kotlin Multiplatform — set `project_type` to `kmp`, use `build.kmp.md`, and let **platform** choose Android vs iOS inside that file. Shared code may live in `shared`, in `composeApp` (which can also be the Android host), or under another name the project uses; resolve the Android Gradle module or iOS Xcode host from that project's Gradle or Xcode configuration. An Xcode-only or single-platform Gradle app without shared Kotlin means native. **If you're not sure, ask the user.** Record `project_type`, `build_file` and `device_file` (from **platform**), then read those two files.

### 3. Resolve the project profile
Read **`references/project-profile.md`** and resolve every value in the build file's *Values to resolve* section from the project itself, falling back to the build file's defaults only where the project says nothing. Write them, and the files each came from, to `profile`, with `resolved_at` = the current commit.

---

## Setup

### 1. Set up the checkout
**With `workspace = worktree`:**
```bash
git worktree add --detach "$(realpath <run_dir>)/worktree" <bad_commit>
```
Record its path as `worktree`. A fresh checkout lacks the gitignored files the build needs, so copy them from the user's checkout to the same paths in the worktree. List them with `git ls-files --others --ignored --exclude-standard --directory` (`--directory` lists an ignored folder like `node_modules/` as one line, not every file in it) and take the local config (e.g. `local.properties`, `.xcode.env.local`), not dependencies, build output or caches. Never copy secrets (`.env*`, Firebase plist/json, signing config): the user provides those (see *workspace*). Show the user the worktree path and the secret files the build needs (from the list above), and wait until they confirm those are in place. If unsure which, show the list and ask. Record what was copied. Don't record `original_branch`/`original_sha`: the user's checkout is never touched. Then continue at *Add to the state file* below.

**With `workspace = in-place`:** record where to return, then detach.
```bash
git rev-parse --abbrev-ref HEAD    # original branch ("HEAD" means you started detached)
git rev-parse HEAD                 # original SHA
```
Write both to the state file **before** detaching, so Finish can always tell whether the repo was touched. Then:
```bash
git switch --detach <bad_commit>   # from here on, nothing moves your branch
```
Add to the state file:
- `start_commit` = `bad_commit`: the backward search measures from it, even after `bad_commit` moves;
- `last_build` empty, so the first build is a full one;
- `phase: setup`.

With `in-place`, remind the user this checkout is in use until the run finishes: edits made in it would end up in the builds under test, or stashed away.

### 2. Pick the device
Follow the device file's *Pick and boot*. If several devices of the platform are running, pick one and pass its id everywhere: build command, Argent tools, device commands. Record it as `device_id`. Rebooting is a last resort (device file: *Recovery*).

### 3. Run the build file's *Setup (once)*
E.g. checking for a dev server the user already runs. It also sets any initial `build_state`.

### 4. Build the bad commit and record the repro flow
1. Run Steps B–D on `bad_commit`. The device is now in the same starting state every later test will start from.
2. Read **`references/repro-flow.md`** and load `argent-create-e2e`, then record the criteria's reproduction steps as an e2e flow named `bisect-repro`. Record it outside the repo, so no checkout or clean-tree check can touch it: `e2e-start-recording` with `project_root: <run_dir>/flow`. The flow starts with a launch and a wait for **`home_screen_element`**, and ends on the screen where GOOD vs BAD shows; the reference covers selectors, scrolling, ads, preconditions and pop-ups.
3. Run Step E on `bad_commit`; under `fresh` it wipes first, since recording left the app logged in. **If it isn't BAD, stop and tell the user**: the criteria or the flow don't reproduce the bug. If `runs_per_commit` > 1 and not every run showed BAD, tell the user how often it did, and suggest raising `runs_per_commit`: at that rate, the same number of clean runs may not be enough for a trustworthy GOOD.

---

## Per-commit loop

Steps A–E test one commit. The backward search and the bisect phase both use them.

### Backward search
**If `good_commit` was given,** first check it's an ancestor of `bad_commit`: `git merge-base --is-ancestor <good_commit> <bad_commit>`. If not (e.g. the build came from a release branch), use `git merge-base <good_commit> <bad_commit>` as `good_commit` instead. Then run Steps A–E on it. GOOD → skip the backward search and go to the bisect phase. NOT-YET → apply the NOT-YET rule below from this commit. BAD or SKIP → clear `good_commit` and search as below.

Set `phase: backward`. Candidate `i` (for `i = 1 … max_steps`) is the newest main-line commit at least 7·2^(i−1) days older than `start_commit`, i.e. 1, 2, 4, 8, 16, 32 weeks back:
```bash
git log -1 --format=%cs <start_commit>    # anchor date (committer date)
git log -1 --first-parent --format='%H %cs %s' --before='<anchor − 7·2^(i−1) days>' <start_commit>
```
Run Steps A–E on each candidate, then:
- **GOOD** → record `good_commit`, stop, go to the bisect phase.
- **BAD** → record it as the new `bad_commit` (tighter bound), continue.
- **SKIP** → continue.
- **NOT-YET** (the feature under test doesn't exist at this commit) → stop going back. Test the midpoint between this commit and the last BAD one (`git rev-list --first-parent <this>..<last_bad>`) and repeat until you hit a commit where the feature exists. If it's GOOD, use it as `good_commit`; if every commit that has the feature is BAD, report "present since the feature was added" with the earliest such commit.

If `git log` returns nothing (history exhausted) or `max_steps` runs out without a GOOD, report "no good commit found in range" and stop.

### Step A: Check out
```bash
git switch --detach <commit>
```
In the bisect phase, `git bisect` has already checked the commit out, so skip this step.

### Step B: Decide what to redo
**In order.** "Changed" means it shows up in `git diff --name-only <last> <commit>`, against the matching entry in the state file.

**Submodules first:** if `.gitmodules` exists, run `git submodule update --init --recursive`. Neither `git switch` nor `git bisect` moves submodules, so without this the build uses the previous commit's submodule code.
1. **Re-resolve the profile** if any file it came from changed since `profile.resolved_at` (see `references/project-profile.md`). Use this commit's values from here on, and set `resolved_at`.
2. **Follow the build file's *Per commit: what to redo*,** in order. It decides what to install, whether to rebuild, and whether to restart a helper; Step C acts on it.

### Step C: Close, wipe, build
1. **Close the app** (device file: *Close the app*).
2. **If `app_state = fresh`, wipe app data** (device file: *Wipe app data*; the variant depends on whether a rebuild is coming).
3. **If the build file decided to build,** follow its *Build and install*, running the build command detached with its exit code recorded, then poll for the `.exit` file:
   ```bash
   rm -f <run_dir>/<short_sha>-build.exit    # a commit can be built twice (Confirm, retries); never poll an old result
   nohup sh -c '<build command>; echo $? > <run_dir>/<short_sha>-build.exit' > <run_dir>/<short_sha>-build.log 2>&1 &
   ```
   The build command must, in a shell with no terminal: never prompt (no device or port pickers; set `CI=1` on the build command only, never on a dev server, which `CI` can switch into a no-reload mode), build to `device_id`, not start its own dev server, and exit once the app is installed. Check this on the first build (Setup 4) and fix the command before the loop starts if it prompts or stays attached.

   **Judge the build by the `.exit` file,** not by the app on screen (an old build can be on screen too):
   - **`0`** → success.
   - **Non-zero, or an obvious compile error** → check the build file's *Traps*, then **SKIP** (`build-failed`).
   - **No file after ~20 min** (cold native builds routinely take over 10) → stop the build first, or it can install its app over the next commit's: `lsof -t -a -d 1,2 <run_dir>/<short_sha>-build.log | xargs -r kill` (only processes writing to that log as stdout/stderr: the build and everything it started, not a `tail -f` or an editor). Running the `lsof` part again must print nothing. Then **SKIP**.
4. **After a successful build,** save the installed binary (device file: *Save the installed binary*) so later commits can reuse it and wipes don't need a rebuild. Set `last_build` (commit, build identity, binary path).
5. **No build:** the installed binary is reused; the build file says if anything needs waiting for.

### Step D: Clear screens before replay
Follow the build file's *Screens to clear before replay*, then dismiss anything listed in `known_popups` that's showing.

### Step E: Replay and judge
Replay `runs_per_commit` times: `e2e-execute` with `name: bisect-repro`, `project_root: <run_dir>/flow`, `device: <device_id>`. **Under `app_state = fresh`, every replay starts from wiped data:** Step C wiped before the first one; before every further replay and every retry, wipe again (device file: *Wipe app data*, reusing-the-binary variant) and redo Step D. Otherwise the next replay starts logged in and the flow's login steps fail. After each run, judge the final screen (the returned screenshot/tree; take a `screenshot` if needed) against **criteria**.

If the replay fails:
- **On a screen the flow doesn't expect** (a cast/device-picker sheet, a permission or rating prompt) → not a verdict. Dismiss it, add it to `known_popups` and a `when:` guard to the flow (see `references/repro-flow.md`), and rerun.
- **At the home-screen wait** → the app didn't load. Screenshot it. For Expo / React Native, follow the build file's *Screens to clear* / *Traps* first (launcher, bundling, Metro recovery). A confirmed Metro/device outage after recovery → stop, no verdict. A repeatable bundle/load failure at this commit after recovery → **SKIP** (same as "app wouldn't load"). A crash or blank screen counts as a crash: retry. Under `keep`, retry once with wiped data first: older code can crash on data a newer commit wrote. After ~3 crashes → **SKIP**.
- **At a precondition check** → the flow didn't reach the state the bug needs. **Never BAD**: retry once, then treat it like the next case.
- **Later in the flow** → the UI differs at this commit and the flow can't drive it. Do the criteria steps by hand (`describe`, `gesture-tap`, `run-sequence`, plus the build and device files' *Extra inspection tools*; fresh coordinates every time) and mark the result **manual**.

**Verdict:**
- **BAD**: any run shows the bad behavior.
- **GOOD**: every run shows the good behavior.
- **NOT-YET**: the screen/feature under test doesn't exist yet.
- **SKIP**: build failed, app wouldn't load, kept crashing, a consistent error screen, or neither description fits.

Add a row to the verdicts table: commit, date, verdict, rebuilt / reused / manual, and any note (e.g. non-strict install).

---

## Bisect phase (after a good commit is found)

Set `phase: bisect`.
```bash
git bisect start --first-parent <bad_commit> <good_commit>
```
`--first-parent` tests only main-line commits, which build more reliably than half-finished branch commits. For each commit bisect checks out, run Steps B–E, then:
```bash
git bisect good | bad | skip          # NOT-YET → skip
```
Repeat until git prints `<hash> is the first bad commit`.

**Resuming mid-bisect:** `git bisect log` is the truth, not the verdicts table: the session may have died between saving a verdict and running `git bisect good/bad`. Only mark the commit HEAD is on, and only if it was tested (a verdicts row for exactly that commit that the log doesn't have yet); otherwise test it first.

Note the culprit, then:
```bash
git bisect reset
```
If the culprit is a merge commit, report it as the PR that introduced the bug and offer to bisect inside it (`git bisect start <merge> <merge>^1`, without `--first-parent`).

### Confirm the culprit
Set `phase: confirm`. **Mandatory: never skip it.** One wrong verdict sends bisect to the wrong commit with no warning, and in a real run this step caught one. Run Steps A–E on the culprit's first parent (`<culprit>^1`) and then the culprit, with `runs_per_commit` ≥ 2. Before each of the two, run the build file's *Before Confirm*, whatever Step B decides. Expect GOOD then BAD. If you see anything else, report the result as **unconfirmed** along with what you saw.

---

## Finish (always run: success, failure, or abort)

### Restore the repo
**With a worktree** (`worktree` is set), the user's checkout was never touched: skip *Restore the repo* and the smoke check. Stop any build still running, and the dev server started from the worktree (it serves code that is about to be deleted). Then remove it, and go to the report:
```bash
git -C <repo_root> worktree remove --force <worktree>
```
After reporting, remove `<run_dir>` unless the user wants to keep it (the flow in `<run_dir>/flow/` can be reused for a later run).

If the state file has no `original_sha`, the run stopped before Setup 1 and the repo is untouched: skip *Restore the repo* and the smoke check, and go straight to the report. Otherwise, set `phase: finish`, and take the original branch and SHA from the state file. If a build is still running, stop it first, the same way as on a Step C timeout.
```bash
git bisect reset                  # only if a bisect is still running
git switch <original_branch>      # or `git switch --detach <original_sha>` if you started detached
git rev-parse HEAD                # must print <original_sha>
```
Then redo Steps B–C for the original commit with its own toolchain; the build file's *Traps* cover anything extra, like a clean reinstall.

### Smoke-check before declaring done
Build and launch once at the original commit and confirm `home_screen_element` loads. If it fails, the tree may need a cache the install didn't rebuild: **report the failure and the error; do not claim the repo is restored.** After reporting, remove `<run_dir>` unless the user wants to keep it (the flow in `<run_dir>/flow/` can be reused for a later run).

### Report to the user
- **Found:** culprit hash, title, author, date; whether it was confirmed; the PR if it's a merge.
- **Not found:** say so plainly and why (no good commit within `max_steps`, too many skips, criteria never matched).
- The verdicts table from the state file.
- Side effects: the device file's *Side effects to report*, and whether any helper the run started (e.g. a dev server) is still running.
- Any stashes the run made (`git stash list | grep 'bisect: build dirt'`): the user can inspect or drop them.
- If `user_stash` is set: the user stashed changes before the run. Find its entry (`git stash list --format='%gd %H' | grep <user_stash>`) and tell them `git stash pop <that entry>` brings them back. Not a bare `git stash pop`, which would take the run's newest stash if it made one.

Then set `phase: done`, so a kept `run_dir` is never offered for resuming.

---

## Token budget (this loop runs many times, so keep each pass cheap)

- **Never read a full build/install log into context.** `grep`/`tail -n 20` for the failure markers only; raw build output is thousands of tokens of noise.
- **Reuse the tree** every action already returns; don't call `describe` again when a fresh one exists.
- **Delegate Steps A–C (checkout, decide, install, build) to a sub-agent on the cheapest capable model** (e.g. Haiku in Claude Code). Brief it with the ground rules, the `run_dir` path (it must not work out its own), the `worktree` path if set (its working directory for everything), `references/project-profile.md`, the run's build and device files, and the per-commit file names (`<run_dir>/<short_sha>-install.log` / `-build.log` / `-build.exit`, never shared between commits). It reads `profile`, `last_build` and `build_state` from the state file and writes them back. Have it return only `ready (rebuilt)` / `ready (reused)` / `build-failed` plus the ~20 relevant log lines, or `needs-user: <question>`. Wherever the skill or a reference says to ask the user (a missing toolchain, a dependency-manager switch, restarting the user's dev server), the sub-agent must stop and return `needs-user`; never guess or install. Ask the user, then send the answer back to the sub-agent. Keep Steps D–E, the bisect decisions and the confirmation on the strong model. If your agent has no sub-agents, say so rather than silently running everything on the expensive model.
