# ios-native-app

Minimal SwiftUI fixture used by the search-first-bad-commit native iOS cell.

## Build / install

From this directory, build for the booted simulator with the shared scheme:

```bash
xcodebuild -project ios-native-app.xcodeproj -scheme ios-native-app -configuration Debug \
  -destination "id=<simulator-udid>" -derivedDataPath <run_dir>/dd build \
  CODE_SIGNING_ALLOWED=NO
```

Install the `.app` whose bundle ID is `com.ariadne.iosnative` with `xcrun simctl install`.

## UI under test

Home screen accessibility labels:

- `Home desktop`
- `Depth increment` (button)
- `Depth value` (counter text)

Depth should increase by 1 on each tap of `Depth increment`. Change `DepthHelper.advanceDepth` in one place to plant a regression.