# Device file: Android emulator

## Pick and boot
Call `list-devices` and pick the running emulator serial (state `"device"`). If none, `boot-device` with the first AVD from the `avds` list.

**Boot fallback:** if `boot-device` times out, or the emulator keeps getting shut down, start it yourself, detached so it outlives your shell, and cold:
```bash
nohup "${ANDROID_HOME:-$ANDROID_SDK_ROOT}/emulator/emulator" -avd <avd> -no-snapshot-load > <run_dir>/emulator.log 2>&1 &
```
Wait until `adb -s <serial> shell getprop sys.boot_completed` prints `1`.

## Connect to the dev server
Only if the build file uses one: `adb -s <serial> reverse tcp:<port> tcp:<port>`, so the app reaches it through `localhost`. Redo it after any emulator reboot.

## Close the app
`adb -s <serial> shell am force-stop <bundle_id>`

## Wipe app data
- **Rebuild coming:** `adb -s <serial> uninstall <bundle_id>` (the build installs a clean copy).
- **Reusing the binary:** `reinstall-app` with the saved binary (uninstalls, then installs).

## Save the installed binary
Debug builds are a single APK:
```bash
rm -rf <run_dir>/build && mkdir -p <run_dir>/build
adb -s <serial> pull "$(adb -s <serial> shell pm path <bundle_id> | head -1 | tr -d '\r' | sed 's/^package://')" <run_dir>/build/app.apk
```

## Dismiss a sheet or menu
`button` `back`.

## Recovery
If the app is stuck or crashing, try `reinstall-app` first. Emulators sometimes disappear during long Gradle builds: check `list-devices` before launching, boot only if the device is gone (fallback above), then redo *Connect to the dev server*.

## Extra inspection tools
None beyond `describe`.

## Side effects to report
Under `app_state = fresh`: the app's data was wiped (the user must log in again).
