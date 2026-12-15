# Ariadne Skills

![Ariadne Skills](assets/ariadne-skills.jpg)

These are skills I use day to day and like to share with the community. More will show up here from time to time.

## Skills

| Skill | What it does |
| --- | --- |
| [`search-first-bad-commit`](skills/search-first-bad-commit/) | Finds the commit that introduced a UI regression (React Native, Expo, or native iOS/Android) by rebuilding older commits, replaying a repro with Argent, then running `git bisect` |

More skills go under `skills/`.

## Fixture apps

`search-first-bad-commit` is exercised against a matrix of apps. Each cell gets a short fixed commit range with one planted UI regression; CI asks the agent to find that commit (without telling it the answer) and checks the result.

[![test-bisect status](https://raw.githubusercontent.com/kot331107/ariadne-skills/test-bisect-status/matrix.svg)](https://github.com/kot331107/ariadne-skills/actions/workflows/test-bisect.yml)

🟢 pass · 🔴 fail · ⚪ skipped
