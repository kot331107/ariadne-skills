# Device file: iOS simulator

## Pick and boot
Call `list-devices` and pick the booted simulator UDID (state `"Booted"`). If none, `boot-device` with the right UDID. Simulators run under macOS's simulator service, not your shell, so they survive your shell exiting.

## Connect to the dev server
Nothing to do: the simulator shares the Mac's network, so `localhost` reaches a dev server on the Mac.

## Close the app
`xcrun simctl terminate <udid> <bundle_id>` (ignore "not running").

## Wipe app data
- **Rebuild coming:** `xcrun simctl uninstall <udid> <bundle_id>` (the build installs a clean copy).
- **Reusing the binary:** `reinstall-app` with the saved binary (uninstalls, then installs).
- **Either way:** `xcrun simctl keychain <udid> reset`: keychain items survive an uninstall. This resets the whole simulator's keychain.

## Save the installed binary
```bash
rm -rf <run_dir>/build && mkdir -p <run_dir>/build
cp -R "$(xcrun simctl get_app_container <udid> <bundle_id> app)" <run_dir>/build/
```

## Dismiss a sheet or menu
There's no back button: swipe the sheet down, or tap its close control (find it with `describe`).

## Recovery
If the app is stuck or crashing, try `reinstall-app` first. If the simulator is gone, check `list-devices` and boot it only then.

## Extra inspection tools
`native-find-views`, `native-full-hierarchy`, `native-view-at-point`: the UIKit view tree, mostly useful for native apps.

## Side effects to report
Under `app_state = fresh`: the app's data was wiped (the user must log in again) and the simulator's keychain was reset.
