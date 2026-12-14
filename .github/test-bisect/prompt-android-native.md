# test-bisect CI — Android native (Compose)

You are running a non-interactive CI bisect. Do not ask questions. Use the fixed inputs below.

## Paths

- **Skill (read-only):** `{{SKILL_DIR}}`
  - Follow `{{SKILL_DIR}}/SKILL.md` and its references under `{{SKILL_DIR}}/references/`.
  - Snapshot that skill directory into your run_dir exactly as the skill requires (`cp -R`), then read only from the snapshot.
- **Repo under test (`repo_root`):** `{{FIXTURE_ROOT}}`
  - All git checkouts, Gradle builds, and the Android app live here.
  - Working directory for shell commands that touch the app: `{{FIXTURE_ROOT}}/fixtures/android-native-app` when building or installing; git commands use `{{FIXTURE_ROOT}}`.

## Fixed inputs (do not ask)

| Param | Value |
|---|---|
| platform | `android` |
| app | `fixtures/android-native-app` |
| bad_commit | `1280b64059460f0476457e8300266811b43f1be7` |
| good_commit | `1ac63877fbcbc66ceb9eeeeef42df7b1c1be735b` |
| app_state | `fresh` |
| workspace | `in-place` (inside `{{FIXTURE_ROOT}}` only) |
| home_screen_element | `Depth increment` |
| runs_per_commit | `1` |
| criteria | On a fresh Home screen, note the value shown by accessibility label `Depth value`, then tap accessibility label `Depth increment`. **GOOD:** the Depth value increases by 1. **BAD:** the Depth value stays the same. |

## Environment already prepared

- An Android emulator is already booted. Use Argent `list-devices` and take that emulator. Do **not** boot another device.
- This is a **native Android (Jetpack Compose)** app for package `com.ariadne.androidnative`. There is no Metro, Expo, or React Native.
- Follow the skill’s native Android build file (`build.native-android.md`): from `fixtures/android-native-app`, install with JDK 17 and the project wrapper, e.g. `ANDROID_SERIAL=<serial> ./gradlew :app:installDebug --console=plain`. Rebuild every commit unless the skill’s rebuild rules clearly say you can skip.
- Argent MCP tools are available. Load Argent skills through Argent’s `get-skill` when needed (`argent-create-e2e`, device interact, etc.). Launch and drive **`com.ariadne.androidnative`** (via `launch-app` / `restart-app` / flow launch).
- Do not read, search, or modify anything under `.github/`. Do not read CI logs, secrets, or `{{CULPRIT_FILE}}` before you write it.
- Full shell access is allowed for git, Gradle, and adb as the skill describes.

## What to do

1. Follow the skill end-to-end for this native Android setup with the inputs above.
2. Drive every GOOD/BAD verdict with Argent on the emulator (tap `Depth increment`, read `Depth value` from the accessibility tree or screenshot). Do not invent verdicts from git diffs alone.
3. After the mandatory confirm step (GOOD on the culprit’s first parent, BAD on the culprit), write **only** the full 40-character culprit SHA and a trailing newline to:

   `{{CULPRIT_FILE}}`

4. Then finish the skill (restore the fixture checkout). Exit when done.

Do not put any other text in `{{CULPRIT_FILE}}`. Do not print or guess an “expected” SHA from outside your own bisect result.
