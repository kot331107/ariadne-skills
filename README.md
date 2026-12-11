# Ariadne Skills

![Ariadne Skills](assets/ariadne-skills.jpg)

Agent skills for mobile app work — publishable recipes that coding agents follow, with a small Expo app to exercise them.

## Skills

| Skill | What it does |
| --- | --- |
| [`search-first-bad-commit`](skills/search-first-bad-commit/) | Finds the commit that introduced a UI regression (React Native, Expo, or native iOS/Android) by rebuilding older commits, replaying a repro with Argent, then running `git bisect` |

More skills go under `skills/`.

## Fixture app

[`fixtures/expo-app/`](fixtures/expo-app/) is a Yarn 4 Expo app used to try skills and Argent-driven UI flows on iOS simulator and Android emulator.

```bash
cd fixtures/expo-app
corepack enable
yarn install
yarn expo start
```
