# ariadne-skills

- `skills/` holds publishable skills. For `search-first-bad-commit`, bump `metadata.version` in `SKILL.md` (quoted SemVer `x.y.z`) whenever that skill's body or bundled `references/` change.
- `fixtures/` holds test apps used to exercise skills (`fixtures/expo-app/`, `fixtures/android-native-app/`, `fixtures/ios-native-app/`).

## Git

- **Do not commit or push to `main` directly.** If the current branch is `main`, create/switch to a dedicated branch first, then commit and open a PR from there.

## `search-first-bad-commit` fixtures

When adding a **new fixture / app** for this skill (or a new platform matrix cell that uses its own history):

1. **Sow a short linear history** of about **10–15 commits** on a dedicated tip the CI can check out. Keep that range stable for the test flow (known-good bound → known-bad tip), not “whatever HEAD is.”
2. **Plant one intentional UI regression** in that history (the hidden first-bad commit). The agent must find it via Argent + bisect; do not put the culprit SHA in the prompt, skill, or fixture docs.
3. **Encode the search range in the CI harness** for that app (prompt / workflow env): fixed `good_commit` and `bad_commit` (or tip) spanning those ~10–15 commits. The prompt must treat those as **hard bounds** (no backward search / `max_steps: 0`); commits before the good bound often lack the fixture app and will confuse the agent.
4. **Store the expected culprit SHA in a GitHub Actions secret** so `verify.py` can check the agent’s answer without exposing it to the agent.
5. **Keep the range reachable after merge.** Prefer a **merge commit** (not squash/rebase) into `main`, and publish **permanent tags** for both bounds so humans (and CI) can find them without digging through prompts:

   | Bound | Tag pattern | Example |
   | --- | --- | --- |
   | Known-good (lower) | `fixture/<app>/good-bound` | `fixture/android-native-app/good-bound`, `fixture/expo-app/good-bound` |
   | Known-bad tip (upper) | `fixture/<app>/bad-tip` | `fixture/android-native-app/bad-tip`, `fixture/expo-app/bad-tip` |

   CI checks out the **bad tip** (with full history). Squash + deleting the feature branch can drop the original SHAs from `main` history while prompts still pin them.

6. **Warm Gradle caches on `main` after tip or dependency changes.** `test-bisect` is triggered by a push to `main` that touches skill / harness / workflow paths, then runs only when that SHA is the merge commit of a PR into `main`, with **cache-mode: read**, so it can only **restore** caches in the default branch scope. Populate caches with [warm-test-bisect-gradle-cache](.github/workflows/warm-test-bisect-gradle-cache.yml) (`push` to `main` on fixture lockfile/Gradle paths, or **Actions → workflow_dispatch** on `main`). Do not rely on tag-triggered runs: caches saved under a tag ref are not restored by `test-bisect`. After moving `fixture/<app>/bad-tip`, dispatch that workflow on `main` before the next bisect if no matching `main` path push already warmed the keys. Latest per-app circles are published to the `test-bisect-status` branch (`matrix.svg`), not by committing to `main`.

### Secrets: one per app (preferred)

Use **one repository secret per fixture/app**, not a single multi-hash blob:

| Pattern | Example |
| --- | --- |
| `TEST_BISECT_EXPECTED_SHA_<APP>` | `TEST_BISECT_EXPECTED_SHA` (Expo Development Build), `TEST_BISECT_EXPECTED_SHA_ANDROID_NATIVE` (Android native Compose), `TEST_BISECT_EXPECTED_SHA_IOS_NATIVE` (native SwiftUI iOS) |

**Why not one JSON collection of all hashes:** a shared secret is harder to rotate per app, easier to mis-key in the workflow, and couples unrelated fixtures. One secret per app matches the existing Expo Development Build setup and keeps each matrix cell’s wiring obvious.

Wire each cell to its own secret in the workflow (or map `app id → secret` explicitly in YAML). Never pass the expected SHA into the agent prompt or `CURSOR_*` / skill context.
