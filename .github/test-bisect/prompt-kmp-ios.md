# test-bisect CI — KMP (Compose Multiplatform, iOS)

You are running a non-interactive CI bisect. Do not ask questions. Use the fixed inputs below.

## Paths

- **Skill (read-only):** `{{SKILL_DIR}}`
  - Follow `{{SKILL_DIR}}/SKILL.md` and its references under `{{SKILL_DIR}}/references/`.
  - Snapshot that skill directory into your run_dir exactly as the skill requires (`cp -R`), then read only from the snapshot.
- **Repo under test (`repo_root`):** `{{FIXTURE_ROOT}}`
  - All git checkouts, Gradle/Xcode builds, and the iOS app live here.
  - Working directory for shell commands that touch the app: `{{FIXTURE_ROOT}}/fixtures/kmp-app` when building or installing; git commands use `{{FIXTURE_ROOT}}`.

## Fixed inputs (do not ask)

| Param | Value |
|---|---|
| platform | `ios` |
| app | `fixtures/kmp-app` |
| bad_commit | `f0acbbd25c3683ef28b2dd4ded32c0184456bfc4` (`fixture/kmp-app/bad-tip`) |
| good_commit | `e938b474e5a06fd565cac31da5b6ab129ed96401` (`fixture/kmp-app/good-bound`) |
| app_state | `fresh` |
| workspace | `in-place` (inside `{{FIXTURE_ROOT}}` only) |
| home_screen_element | `Depth increment` |
| runs_per_commit | `1` |
| max_steps | `0` (do **not** run the skill’s backward search) |
| criteria | On a fresh Home screen, note the value shown by accessibility label `Depth value`, then tap accessibility label `Depth increment`. **GOOD:** the Depth value increases by 1. **BAD:** the Depth value stays the same. |

## Hard search range (do not leave)

- **Lower bound (inclusive):** `good_commit` / `fixture/kmp-app/good-bound`
- **Upper bound (inclusive):** `bad_commit` / `fixture/kmp-app/bad-tip`
- Only test commits reachable by `git rev-list --first-parent good_commit..bad_commit` (plus `good_commit` itself when verifying the known-good bound).
- **Never** check out, build, or judge any commit **before** `good_commit`. The app does not exist (or is not this fixture) outside this range; leaving it will break the run.
- **Never** clear `good_commit` or start the skill’s backward / week-based search. If `good_commit` is not GOOD, or `bad_commit` is not BAD, **stop** and write nothing to `{{CULPRIT_FILE}}`.
- `git bisect start --first-parent` must use exactly these two SHAs as the bounds.

## Environment already prepared

- An iOS simulator is already booted. Use Argent `list-devices` and take that simulator. Do **not** boot another device.
- This is a **Compose Multiplatform** iOS app for bundle id `com.ariadne.kmp`. There is no Metro, Expo, or React Native.
- The **KMP iOS host** is in scope for this run (not Expo, not Android). Set `project_type` to `kmp` and follow the skill’s KMP build reference (`references/build.kmp.md`) with **platform** `ios`: from `fixtures/kmp-app`, build with JDK 17, the project wrapper, and `xcodebuild` for the `iosApp` scheme on the booted simulator. Rebuild unless every changed file is known to be irrelevant to this iOS host, as that file describes. Shared Kotlin and iOS host changes always rebuild.
- Argent MCP tools are available. Load Argent skills through Argent’s `get-skill` when needed (`argent-create-e2e`, device interact, etc.). Launch and drive **`com.ariadne.kmp`** (via `launch-app` / `restart-app` / flow launch).
- Do not read, search, or modify anything under `.github/`. Do not read CI logs, secrets, or `{{CULPRIT_FILE}}` before you write it.
- Full shell access is allowed for git, Gradle, xcodebuild, and simctl as the skill describes.

## What to do

1. Follow the skill end-to-end for this KMP iOS setup with the inputs above.
2. Drive every GOOD/BAD verdict with Argent on the simulator: tap `Depth increment`, then read `Depth value` from Argent result text. Prefer the accessibility tree from that tap or a flow replay when it already includes the literal label `Depth value`. CI verification requires `Depth value` in observation arguments or result text—do not rely on screenshot pixels alone. When a step returns only an image, call a textual observe step such as `describe` (or `await-ui-element`) whose output includes `Depth value` before marking GOOD or BAD. Do not invent verdicts from git diffs alone.
3. After the mandatory confirm step (GOOD on the culprit’s first parent, BAD on the culprit), write **only** the full 40-character culprit SHA and a trailing newline to:

   `{{CULPRIT_FILE}}`

4. Then finish the skill (restore the fixture checkout). Exit when done.

Do not put any other text in `{{CULPRIT_FILE}}`. Do not print or guess an “expected” SHA from outside your own bisect result.
