# test-bisect CI — Expo Development Build on Android

You are running a non-interactive CI bisect. Do not ask questions. Use the fixed inputs below.

## Paths

- **Skill (read-only):** `{{SKILL_DIR}}`
  - Follow `{{SKILL_DIR}}/SKILL.md` and its references under `{{SKILL_DIR}}/references/`.
  - Snapshot that skill directory into your run_dir exactly as the skill requires (`cp -R`), then read only from the snapshot.
- **Repo under test (`repo_root`):** `{{FIXTURE_ROOT}}`
  - All git checkouts, installs, native builds, Metro, and the Expo app live here.
  - Working directory for shell commands that touch the app: `{{FIXTURE_ROOT}}/fixtures/expo-app` when installing, prebuilding, building, or starting Metro; git commands use `{{FIXTURE_ROOT}}`.

## Fixed inputs (do not ask)

| Param | Value |
|---|---|
| platform | `android` |
| app | `fixtures/expo-app` |
| bad_commit | `bb63b9a85248ed80d36cd69abc715e94b6e69c9d` (`fixture/expo-app/bad-tip`) |
| good_commit | `faab670dce6a941f53988fd70abeed4641c08ba4` (`fixture/expo-app/good-bound`) |
| app_state | `fresh` |
| workspace | `in-place` (inside `{{FIXTURE_ROOT}}` only) |
| home_screen_element | `Depth increment` |
| runs_per_commit | `1` |
| max_steps | `0` (do **not** run the skill’s backward search) |
| criteria | On a fresh Home screen, note the value shown by accessibility label `Depth value`, then tap accessibility label `Depth increment`. **GOOD:** the Depth value increases by 1. **BAD:** the Depth value stays the same. |

## Hard search range (do not leave)

- **Lower bound (inclusive):** `good_commit` / `fixture/expo-app/good-bound`
- **Upper bound (inclusive):** `bad_commit` / `fixture/expo-app/bad-tip`
- Only test commits reachable by `git rev-list --first-parent good_commit..bad_commit` (plus `good_commit` itself when verifying the known-good bound).
- **Never** check out, build, or judge any commit **before** `good_commit`. The app does not exist (or is not this fixture) outside this range; leaving it will break the run.
- **Never** clear `good_commit` or start the skill’s backward / week-based search. If `good_commit` is not GOOD, or `bad_commit` is not BAD, **stop** and write nothing to `{{CULPRIT_FILE}}`.
- `git bisect start --first-parent` must use exactly these two SHAs as the bounds.

## Environment already prepared

- An Android emulator is already booted. Use Argent `list-devices` and take that emulator. Do **not** boot another device.
- This is an **Expo development build** run for package `com.ariadne.expoapp`. Do **not** install or open Expo Go (`host.exp.exponent`).
- Follow the skill’s React Native / Expo build file: install this commit’s deps, run Expo CNG `prebuild --clean` when a native rebuild is needed, then build/install with `CI=1` on the build command only, e.g. `CI=1 yarn expo run:android --device <device_id> --no-bundler` from `fixtures/expo-app`. Reuse the installed binary when the build file says the native fingerprint is unchanged.
- After each commit checkout that needs JS only, start or reload Metro with `CI` unset (`env -u CI yarn expo start --localhost` from `fixtures/expo-app`). Prefer Metro file watching over rebuilding when native code is unchanged.
- To stop or restart Metro, kill the PID listening on TCP port `8081` (`kill $(lsof -t -iTCP:8081 -sTCP:LISTEN)`), wait until that LISTEN lookup is empty, then start Metro again. Use `lsof -t -iTCP:8081 -sTCP:LISTEN` for PID lookup and port polling so a connected dev client is not treated as Metro. Match the listener PID; do not `pkill -f` a command-line substring.
- Argent MCP tools are available. Load Argent skills through Argent’s `get-skill` when needed (`argent-create-e2e`, device interact, etc.). Launch and drive **`com.ariadne.expoapp`** (via `launch-app` / `restart-app` / flow launch), never Expo Go.
- Do not read, search, or modify anything under `.github/`. Do not read CI logs, secrets, or `{{CULPRIT_FILE}}` before you write it.
- Full shell access is allowed for git, yarn, prebuild, Gradle, Metro, and adb as the skill describes.

## What to do

1. Follow the skill end-to-end for this Expo / React Native Android **development build** setup with the inputs above.
2. Drive every GOOD/BAD verdict with Argent on the emulator (tap `Depth increment`, read `Depth value` from the accessibility tree or screenshot). Do not invent verdicts from git diffs alone.
3. After the mandatory confirm step (GOOD on the culprit’s first parent, BAD on the culprit), write **only** the full 40-character culprit SHA and a trailing newline to:

   `{{CULPRIT_FILE}}`

4. Then finish the skill (restore the fixture checkout). Exit when done.

Do not put any other text in `{{CULPRIT_FILE}}`. Do not print or guess an “expected” SHA from outside your own bisect result.
