# kmp-app

Minimal Compose Multiplatform fixture used by the search-first-bad-commit KMP cell (Android in CI).

## Build / install (Android)

JDK **17**. Use the project Gradle wrapper from this directory:

```bash
./gradlew :androidApp:installDebug
```

- **module:** `:androidApp`
- **variant:** `debug`
- **applicationId:** `com.ariadne.kmp`

## Run locally (iOS)

Requires Xcode on macOS. From this directory, open the iOS host and run the **iosApp** scheme on a simulator:

```bash
open iosApp/iosApp.xcodeproj
```

Xcode runs a Gradle step to embed the `shared` framework before linking. If the framework is missing, build once from the fixture root:

```bash
./gradlew :shared:embedAndSignAppleFrameworkForXcode
```

## UI under test

Home screen accessibility labels:

- `Home desktop`
- `Depth increment` (button)
- `Depth value` (counter text)

Depth should increase by 1 on each tap of `Depth increment`.