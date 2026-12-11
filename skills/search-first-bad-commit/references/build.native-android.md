# Build file: native Android (Gradle)

For native Android apps built with Gradle, no React Native. Every commit is a native build; there's no dev server.

## Values to resolve
Resolve with the rules in `project-profile.md` and record them in `profile`:
- **module and variant**: from the docs or CI; `./gradlew tasks --group install` lists the `install<Variant>` tasks. A debug variant unless the bug needs another.
- **bundle ID**: the variant's `applicationId`, including any suffix.
- **JDK**: `.java-version`, `.tool-versions`, `gradle/gradle-daemon-jvm.properties`, the CI config (e.g. a `setup-java` step), or the docs. Old commits may need an older JDK: set `JAVA_HOME` in the same command line as the build (macOS: `JAVA_HOME=$(/usr/libexec/java_home -v <version>)`). If it isn't installed, ask the user.
- **Gradle**: always the commit's own wrapper (`./gradlew`), which picks the right Gradle version; never a global `gradle`.
- **build command**: the docs' or CI's build step if it meets the build requirements in `SKILL.md` Step C. Fallback:
  ```bash
  ANDROID_SERIAL=<serial> ./gradlew <module>:install<Variant> --console=plain
  ```
- **build identity**: none.

## Setup (once)
Nothing.

## Per commit: what to redo
1. **Dependencies:** nothing to do; Gradle resolves them during the build.
2. **Rebuild:** always, unless every file changed since `last_build` can't affect the app (docs, tests, CI config, other platforms' code). **When unsure, rebuild.** No rebuild → the installed binary is reused.

## Build and install
Run the build command as `SKILL.md` Step C describes. Leave the Gradle daemon running between commits (never `./gradlew --stop`): warm daemons make builds much faster. A JDK change starts a separate daemon by itself.

## Before Confirm
Clean build: run `./gradlew clean` (same JDK, same command line) before each of the two builds, whatever Step B decided. Stale incremental output is the native version of a stale dev server.

## Screens to clear before replay
Nothing build-specific; the app's own first-launch screens go in `known_popups`.

## Traps
- **A build failure the diff doesn't explain** → one clean build (`./gradlew clean`) before marking SKIP.
- **"Requires Java N" or similar** → switch the JDK (see *JDK*); ask the user if that version isn't installed.
- Gradle needs network access to download dependencies.

## Extra inspection tools
None beyond the device file's.
