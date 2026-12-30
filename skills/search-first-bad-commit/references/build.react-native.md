# Build file: React Native / Expo

For React Native and Expo apps (bare or Expo, on either platform). Device steps it mentions (connecting to the dev server, dismissing a sheet) are in the device file.

## Values to resolve
Resolve with the rules in `project-profile.md` and record them in `profile`:
- **package manager**: from the lockfile (`bun.lock`/`bun.lockb`, `yarn.lock`, `pnpm-lock.yaml`, `package-lock.json`); its version from the `packageManager` field in `package.json`.
- **install command**: the repo's bootstrap/install script or CI's install step. Otherwise the manager's strict install, so each commit gets exactly the versions its lockfile pins: `bun install --frozen-lockfile`, `yarn install --frozen-lockfile` (Yarn 1) / `yarn install --immutable` (Yarn 2+), `pnpm install --frozen-lockfile`, `npm ci`.
- **toolchain:**
  - Node: `.nvmrc`, `.node-version`, `.tool-versions`, `mise.toml`/`.mise.toml`, or the `volta` / `engines.node` fields in `package.json`.
  - Package manager version: the `packageManager` field. For Yarn 2+ and pnpm it only takes effect with Corepack enabled; ask the user if it isn't.
  - iOS pods: if there's a `Gemfile`, use `bundle install` + `bundle exec pod install` instead of a bare `pod install`.
- **stack**: Expo (`expo` dependency) or bare React Native. **Expo CNG:** if `ios/`/`android/` are gitignored they're generated, so run `npx expo prebuild --clean --platform <platform>` before every native build. Before the first one, tell the user these folders will be regenerated, so any local changes in them will be lost.
- **build command**: must meet the build requirements in `SKILL.md` Step C. Fallbacks: Expo `npx expo run:<platform> --device <id> --no-bundler`; bare RN `npx react-native run-ios --udid <udid> --no-packager` / `npx react-native run-android --deviceId <serial> --no-packager`. If the repo wraps these in a script, pass the flags through or call the underlying command from the app directory.
- **bundle ID**: `applicationId` in `build.gradle`, `PRODUCT_BUNDLE_IDENTIFIER` in `.pbxproj`, or `app.json`/`app.config.*`. Include the debug/stage variant suffix if the build uses one.
- **Metro**: start command and port (default `8081`; check `--port` in the start script or `RCT_METRO_PORT`), referred to as `<metro_port>`. Start it in localhost mode where the stack has one (Expo: `--localhost`), so the app reaches it through `localhost` and a network change mid-run can't break the dev-client URL.
- **build identity**: for Expo, the `@expo/fingerprint` hash (Per commit, step 2); none for bare RN.
- **monorepo app flag** (e.g. `--app=<app>`), if the scripts need one.

## Setup (once)
- **Metro:** check `lsof -t -iTCP:<metro_port> -sTCP:LISTEN`. `lsof -ti:<metro_port>` can also list a connected dev client, so PID lookup and port polling use the TCP LISTEN filter.
  - Something is listening → it's the user's Metro. Ask once whether you may restart it when a trigger below fires; if not, ask the user to restart it at those points. Record the answer in `build_state.metro`.
  - Nothing is listening → don't start it yet; *Per commit* step 3 starts it after the first install. Start it (then and on every restart) detached and **without `CI`**: `nohup env -u CI <start command> > <run_dir>/metro.log 2>&1 &`, and wait until the port is listening (poll `lsof -t -iTCP:<metro_port> -sTCP:LISTEN` every 2s, up to 60s); don't rely on a specific log line.
  - If `metro.log` says Metro is running in CI mode, stop it by killing the PID listening on `<metro_port>` (`kill $(lsof -t -iTCP:<metro_port> -sTCP:LISTEN)`), wait until that LISTEN lookup is empty, and start it again without `CI`: in CI mode reloads are off, so every reused binary would get the first commit's JS. Match the listener PID; do not `pkill -f` a command-line substring.
  - A `Port <metro_port> is running this app in another window` warning means Metro is healthy; ignore it.
- **Connect the device** to Metro (device file: *Connect to the dev server*).
- Leave `build_state.last_installed` and `build_state.last_metro_start` **empty**, so the first commit always installs and starts Metro. Don't assume `node_modules` or a running Metro match any commit (e.g. after a pull without reinstalling, they don't).

## Per commit: what to redo
`last_installed` and `last_metro_start` below live in `build_state`. In order, since each step depends on the one before:
1. **Install deps** if any `package.json`, the lockfile, or the patches dir changed since `last_installed`, or the profile found a new Node version (native addons are built per Node version). Use this commit's install command and toolchain, logging to `<run_dir>/<short_sha>-install.log`. If a strict install fails because an old commit's lockfile is out of sync with its `package.json`, fall back to a normal install and note it in the verdicts table. On iOS also install pods if `Podfile`/`Podfile.lock` changed, unless the install or build command does it. Set `last_installed`.
2. **Decide on a native rebuild**, only after step 1, because the fingerprint reads `node_modules`. For Expo, compare the hash from the locally installed `@expo/fingerprint` with the one in `last_build`: `npx --no-install @expo/fingerprint <app_dir> | node -pe 'JSON.parse(require("fs").readFileSync(0)).hash'` (print only the hash; the full JSON is large). Otherwise rebuild if any of these changed since `last_build`: `ios/`, `android/`, `app.json`/`app.config.*`, `react-native.config.js`, `*.podspec`, `Podfile*`, the patches dir, the lockfile, or any workspace package with native code. **When unsure, rebuild.** **Release builds (any build with the JS bundle baked in) rebuild at every commit:** reusing one would test old JS, and release-only bugs (Hermes, minified code, `__DEV__` false) are common. No rebuild → the installed binary is reused; wait ~5s after the checkout so Metro's watcher catches up.
3. **Decide on a Metro restart** with a cache reset (Expo `npx expo start --clear`, bare RN `--reset-cache`). Restart if, since `last_metro_start`, any `package.json`, the lockfile or the patches dir changed (whatever the installer printed), `metro.config.*` or `babel.config.*`/`.babelrc*` changed, or the Node version changed. A running Metro keeps its old code and resolved modules in memory and would bundle the new commit against the old packages; a real run got false BADs from this after a `bun install`. Also restart on a module-not-found crash such as `ENOENT .worklets/*.js`. **If nothing is listening, start it.** Otherwise leave Metro alone: its file watcher picks up the checkout. To restart, stop Metro with `kill $(lsof -t -iTCP:<metro_port> -sTCP:LISTEN)`, wait until that LISTEN lookup is empty, then start it again with a cache reset. Match the listener PID; do not `pkill -f` a command-line substring. Set `last_metro_start`.

## Build and install
- **Android, before a native rebuild where deps changed since `last_build`:** `rm -rf <app_dir>/android/build/generated/autolinking`. That cache refreshes only on some lockfile types (not `bun.lock`) and on the app's own `package.json`, so the build can silently link the old native version.
- **Expo CNG:** prebuild first (see *stack*).
- Run the build command as `SKILL.md` Step C describes.

## Before Confirm
Restart Metro with a cache reset, whatever Step B decided. Stop Metro with `kill $(lsof -t -iTCP:<metro_port> -sTCP:LISTEN)`, wait until that LISTEN lookup is empty, then start it again with a cache reset. Match the listener PID; do not `pkill -f` a command-line substring.

## Screens to clear before replay
**Expo dev client, after a fresh install:** launch the app (`restart-app`) and watch for `"Continue"` for 30s (dev-menu onboarding).
- Found: tap it, wait for the dev tools list to expand, then close the menu (device file: *Dismiss a sheet or menu*).
- If the dev-client launcher (server list) shows instead of the app, tap the `localhost` Metro server.
- Not found within 30s: proceed. Once per install is enough; it doesn't come back on the flow's launch.
- **Before the home wait:** if `describe` shows the launcher, `"Bundling"…%`, or the tools/dev menu, Home isn't ready — wait / re-`describe` (cold bundles can take a minute), dismiss tools if needed, then await `home_screen_element`. Don't judge criteria from those screens.

## Traps
- **Bundling stuck / never reaches Home:** first treat as infra — confirm Metro is listening on `<metro_port>` (and still on `--localhost` when you started it that way), redo the selected platform's device-file *Connect to the dev server* steps (Android: `adb reverse`; iOS simulator: nothing extra — `localhost` already reaches the Mac), reconnect from the launcher, then stop Metro with `kill $(lsof -t -iTCP:<metro_port> -sTCP:LISTEN)`, restart it with a cache reset, and relaunch. Don't burn the session on one Home `await` timeout. After that ladder: if Metro/device is down (port dead, Android reverse fails, emulator/simulator gone) → stop and report the outage (no verdict). A failed `adb reverse` is an Android-only signal; on iOS it cannot diagnose Metro connectivity. If Metro is healthy but this commit still won't finish bundling / reach Home (same redbox or hang after the restart) → **SKIP** that commit and note it; that's a load failure at this SHA, not the UI criteria.
- **Reused binary crashes with a native-mismatch error** (e.g. TurboModule / native component not found) → rebuild native and retest before marking SKIP.
- **Package-manager switch in the range** (e.g. yarn→bun): check the switching commit and the docs for a migration/bootstrap step; ask the user once only if neither says. Crossing it wipes `node_modules` (clean install) and restarts Metro. In Finish, remove `node_modules` before reinstalling if the run crossed one.

## Extra inspection tools
`debugger-component-tree`: the React component tree, for driving the criteria by hand.
