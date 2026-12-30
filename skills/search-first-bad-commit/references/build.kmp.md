# Build file: Kotlin Multiplatform (Compose)

For Compose Multiplatform apps with shared Kotlin and a host for the selected platform. Shared code often lives in `shared` or in `composeApp` (which can also be the Android application); hosts are often `androidApp` and `iosApp`, or names the project uses. **platform** (`android` or `ios`) picks the install path below; the device file is still `device.android.md` or `device.ios.md`. There's no Metro or dev server.

## Values to resolve

Resolve with `project-profile.md` from the KMP app's docs (`AGENTS.md`, README) and Gradle/Xcode layout. Record in `profile`:

- **app root**: directory containing `settings.gradle.kts`, the shared Kotlin module, and the platform host for this run (often the monorepo path to the KMP project).
- **bundle ID**: Android `applicationId` for `:androidApp` (or the Android host module, e.g. `:composeApp`); iOS `PRODUCT_BUNDLE_IDENTIFIER` / `BUNDLE_ID` from the Xcode config.
- **JDK 17** (typical): same rules as `build.native-android.md` — `JAVA_HOME` on the same command line as Gradle and on the environment Xcode's "Compile Kotlin Framework" script inherits (`export JAVA_HOME=…` before `xcodebuild` on iOS).
- **Gradle**: always the commit's wrapper at the app root (`./gradlew`).
- **Android — module and variant**: e.g. `:androidApp` or `:composeApp` + `installDebug` from `./gradlew tasks --group install`.
- **Android — build command** (fallback):
  ```bash
  cd <app_root> && ANDROID_SERIAL=<serial> ./gradlew :androidApp:installDebug --console=plain
  ```
  Adjust the module name if the project differs.
- **iOS — project, scheme, configuration**: `.xcodeproj` under `iosApp/` (or docs / the Xcode host the project uses); `xcodebuild -list -json` for schemes; Debug unless the bug needs Release.
- **iOS — build command** (fallback; Xcode runs the shared module's `embedAndSignAppleFrameworkForXcode` via a build phase — `JAVA_HOME` must be set):
  ```bash
  cd <app_root> && \
  xcodebuild -project iosApp/iosApp.xcodeproj -scheme iosApp -configuration Debug \
    -sdk iphonesimulator -destination "id=<udid>" -derivedDataPath <run_dir>/dd \
    CODE_SIGNING_ALLOWED=NO build && \
  for app in "<run_dir>/dd/Build/Products/Debug-iphonesimulator/"*.app; do \
    [ "$(/usr/libexec/PlistBuddy -c "Print :CFBundleIdentifier" "$app/Info.plist")" = "<bundle_id>" ] && \
      xcrun simctl install <udid> "$app" && break; \
  done
  ```
  Adjust project path and product folder if the layout differs.
- **build identity**: none.

## Setup (once)

Nothing beyond the device file's *Pick and boot*.

## Per commit: what to redo

1. **Dependencies:** nothing separate; Gradle (and Xcode on iOS) resolve during the build.
2. **Rebuild:** always, unless every file changed since `last_build` can't affect the selected app (docs, tests, CI config, the other platform's host). Shared Kotlin (the shared module, often `shared/` or `composeApp/`) and the selected host always require a rebuild. **When unsure, rebuild.** During confirmation (`phase: confirm`), always rebuild the selected host, even when that diff is empty. No rebuild → the installed binary is reused.

## Build and install

Run the **platform**-appropriate command from *Values to resolve* as `SKILL.md` Step C describes.

- **Android:** leave the Gradle daemon running between commits (never `./gradlew --stop`).
- **iOS:** keep `<run_dir>/dd` between commits for incremental Xcode builds; the embed script still runs Gradle for the shared module when inputs change.

## Before Confirm

Always rebuild the selected host after this cleanup, even if Step B would skip because the diff against `last_build` is empty.

- **Android:** `./gradlew clean` at `<app_root>` (same JDK) before each of the two confirm builds.
- **iOS:** `rm -rf <run_dir>/dd` before each confirm build.

## Screens to clear before replay

Nothing build-specific; app first-launch screens go in `known_popups`.

## Traps

Same spirit as `build.native-android.md` / `build.native-ios.md`: one clean build before SKIP on unexplained failures; JDK and Xcode version mismatches on old commits; `CODE_SIGNING_ALLOWED=NO` on simulator builds; network for Gradle. **iOS:** if `embedAndSignAppleFrameworkForXcode` fails, check `JAVA_HOME` is visible to `xcodebuild`.

## Extra inspection tools

None beyond the device file's.
