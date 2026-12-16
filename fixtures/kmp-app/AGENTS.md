# kmp-app

Minimal Compose Multiplatform fixture used by the search-first-bad-commit KMP cell (Android in CI).

## Build / install (Android)

JDK **17**, plus the **Android SDK** with **Platform 35** (via `ANDROID_HOME` / `ANDROID_SDK_ROOT` or `local.properties`). Use the project Gradle wrapper from this directory.

Build the debug APK without a device:

```bash
./gradlew :androidApp:assembleDebug
```

Install on a running emulator or connected device:

```bash
./gradlew :androidApp:installDebug
```

- **module:** `:androidApp`
- **variant:** `debug`
- **applicationId:** `com.ariadne.kmp`

## Run locally (iOS)

Requires Xcode on macOS and JDK **17** (the Xcode build runs the Gradle wrapper to embed `shared`; `JAVA_HOME` or a `java` on `PATH` must be available to that build phase). From this directory, open the iOS host and run the **iosApp** scheme on a simulator:

```bash
open iosApp/iosApp.xcodeproj
```

Xcode runs a Gradle step to embed the `shared` framework before linking.

## UI under test

Home screen accessibility labels:

- `Home desktop`
- `Depth increment` (button)
- `Depth value` (counter text)

Depth should increase by 1 on each tap of `Depth increment`.