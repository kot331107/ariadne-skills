# android-native-app

Minimal Jetpack Compose fixture used by the search-first-bad-commit native Android cell.

## Build / install

JDK **17**. Use the project Gradle wrapper from this directory:

```bash
./gradlew :app:installDebug
```

- **module:** `:app`
- **variant:** `debug`
- **applicationId:** `com.ariadne.androidnative`

## UI under test

Home screen accessibility labels:

- `Home desktop`
- `Depth increment` (button)
- `Depth value` (counter text)

Depth should increase by 1 on each tap of `Depth increment`.
