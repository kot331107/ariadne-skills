# Build file: native iOS (Xcode)

For native iOS apps built with Xcode, no React Native. Every commit is a native build; there's no dev server.

## Values to resolve
Resolve with the rules in `project-profile.md` and record them in `profile`:
- **workspace or project**: the `.xcworkspace` if the project uses CocoaPods, else the `.xcodeproj`.
- **scheme and configuration**: `xcodebuild -list -json` lists the schemes; prefer the one the docs or CI build. Debug unless the bug needs another configuration.
- **bundle ID**: `PRODUCT_BUNDLE_IDENTIFIER` for that scheme and configuration (`xcodebuild -showBuildSettings -scheme <scheme> -configuration <config>`).
- **Xcode version**: `.xcode-version`, the CI config (`DEVELOPER_DIR`, an Xcode-select step), or the docs. Old commits may need an older Xcode: use it with `DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer` in the same command line as the build. If it isn't installed, ask the user.
- **dependencies**: CocoaPods if there's a `Podfile` (`bundle exec pod install` if there's a `Gemfile`, else `pod install`). Swift Package Manager resolves during the build.
- **build command**: the docs' or CI's build step if it meets the build requirements in `SKILL.md` Step C. Fallback (use `-project <proj>` instead of `-workspace` if there's no workspace):
  ```bash
  xcodebuild -workspace <ws> -scheme <scheme> -configuration "<config>" -destination "id=<udid>" -derivedDataPath <run_dir>/dd build \
    && for app in "<run_dir>/dd/Build/Products/<config>-iphonesimulator/"*.app; do \
         [ "$(/usr/libexec/PlistBuddy -c "Print :CFBundleIdentifier" "$app/Info.plist")" = "<bundle_id>" ] && xcrun simctl install <udid> "$app" && break; \
       done
  ```
  It installs the `.app` whose bundle ID matches, not just the first one (an App Clip or a second app target lands in the same folder), and exits non-zero if none matches.
- **build identity**: none.

## Setup (once)
Nothing.

## Per commit: what to redo
1. **Pods:** if `Podfile` or `Podfile.lock` changed since `last_build`, install pods, logging to `<run_dir>/<short_sha>-install.log`.
2. **Rebuild:** always, unless every file changed since `last_build` can't affect the app (docs, tests, CI config, other platforms' code). **When unsure, rebuild.** No rebuild → the installed binary is reused.

## Build and install
Run the build command as `SKILL.md` Step C describes. Keep `<run_dir>/dd` between commits: the shared DerivedData makes each build incremental and much faster.

## Before Confirm
Clean build: `rm -rf <run_dir>/dd` before each of the two tests, whatever Step B decided. Stale incremental output is the native version of a stale dev server.

## Screens to clear before replay
Nothing build-specific; the app's own first-launch screens go in `known_popups`.

## Traps
- **A build failure the diff doesn't explain** (missing module, odd linker error) → one clean build (`rm -rf <run_dir>/dd`) before marking SKIP.
- **An old commit won't build with the current Xcode** (Swift or SDK errors) → use an older Xcode via `DEVELOPER_DIR` if one is installed; otherwise SKIP with a note, and tell the user if it keeps happening.
- **Code-signing errors on a simulator build** → add `CODE_SIGNING_ALLOWED=NO` to the `xcodebuild` command.
- CocoaPods and Swift Package Manager need network access.

## Extra inspection tools
None beyond the device file's.
