# mobile-bisect CI — Expo Go on Android

You are running a non-interactive CI bisect. Do not ask questions. Use the fixed inputs below.

## Paths

- **Skill (read-only):** `{{SKILL_DIR}}`
  - Follow `{{SKILL_DIR}}/SKILL.md` and its references under `{{SKILL_DIR}}/references/`.
  - Snapshot that skill directory into your run_dir exactly as the skill requires (`cp -R`), then read only from the snapshot.
- **Repo under test (`repo_root`):** `{{FIXTURE_ROOT}}`
  - All git checkouts, installs, Metro, and the Expo app live here.
  - Working directory for shell commands that touch the app: `{{FIXTURE_ROOT}}/fixtures/expo-app` when installing or starting Metro; git commands use `{{FIXTURE_ROOT}}`.

## Fixed inputs (do not ask)

| Param | Value |
|---|---|
| platform | `android` |
| app | `fixtures/expo-app` |
| bad_commit | `246366bc4593cb21984f2be6a3855426f05808bc` |
| good_commit | `6db1dde50fd7932fb113c87ac6794d3837bae866` |
| app_state | `fresh` |
| workspace | `in-place` (inside `{{FIXTURE_ROOT}}` only) |
| home_screen_element | `Depth increment` |
| runs_per_commit | `1` |
| criteria | On a fresh Home screen, note the value shown by accessibility label `Depth value`, then tap accessibility label `Depth increment`. **GOOD:** the Depth value increases by 1. **BAD:** the Depth value stays the same. |

## Environment already prepared

- An Android emulator is already booted. Use Argent `list-devices` and take that emulator. Do **not** boot another device.
- Expo Go for SDK 58 is already installed (`host.exp.exponent`). Do **not** run `expo prebuild`, `expo run:android`, or any native rebuild.
- This is an **Expo Go** run: after each commit checkout, start or reload Metro with `CI` unset (`env -u CI yarn expo start --localhost` from `fixtures/expo-app`), open the app in Expo Go, and let JS reload. Prefer Metro file watching over rebuilding.
- Argent MCP tools are available. Load Argent skills through Argent’s `get-skill` when needed (`argent-create-e2e`, device interact, etc.).
- Do not read, search, or modify anything under `.github/`. Do not read CI logs, secrets, or `{{CULPRIT_FILE}}` before you write it.
- Full shell access is allowed for git, yarn, Metro, and adb as the skill describes.

## What to do

1. Follow the skill end-to-end for this Expo / React Native Android + Expo Go setup with the inputs above.
2. Drive every GOOD/BAD verdict with Argent on the emulator (tap `Depth increment`, read `Depth value` from the accessibility tree or screenshot). Do not invent verdicts from git diffs alone.
3. After the mandatory confirm step (GOOD on the culprit’s first parent, BAD on the culprit), write **only** the full 40-character culprit SHA and a trailing newline to:

   `{{CULPRIT_FILE}}`

4. Then finish the skill (restore the fixture checkout). Exit when done.

Do not put any other text in `{{CULPRIT_FILE}}`. Do not print or guess an “expected” SHA from outside your own bisect result.
