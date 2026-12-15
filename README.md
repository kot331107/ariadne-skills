# Ariadne Skills

![Ariadne Skills](assets/ariadne-skills.jpg)

These are skills I use day to day and like to share with the community. More will show up here from time to time.

## Install from your agent

Paste this into your coding agent (Cursor, Claude Code, Codex, or another host that supports the [Skills CLI](https://skills.sh)):

```text
Install search-first-bad-commit for this project by following https://raw.githubusercontent.com/kot331107/ariadne-skills/main/INSTALL.md. If the Skills CLI is unavailable or blocked, use the Manual install section if policy permits it.
```

## Update from your agent

```text
Update search-first-bad-commit using https://raw.githubusercontent.com/kot331107/ariadne-skills/main/INSTALL.md. Follow the Updating section; use the manual refresh steps when the install record says it was installed manually.
```

## Releases

Published versions are on **[GitHub Releases](https://github.com/kot331107/ariadne-skills/releases)**. Watch the repository (Watch → Custom → Releases) to get notified when a new version ships. Release **v0.1.0** notes: [docs/releases/v0.1.0.md](docs/releases/v0.1.0.md).

## Skills

| Skill | What it does |
| --- | --- |
| [`search-first-bad-commit`](skills/search-first-bad-commit/) | Finds the commit that introduced a UI regression (React Native, Expo, or native iOS/Android) by rebuilding older commits, replaying a repro with Argent, then running `git bisect`<br><br>[![test-bisect status](https://raw.githubusercontent.com/kot331107/ariadne-skills/test-bisect-status/matrix.svg)](https://github.com/kot331107/ariadne-skills/actions/workflows/test-bisect.yml) |

More skills go under `skills/`.

## Fixture apps

`search-first-bad-commit` is exercised against a matrix of apps. Each cell gets a short fixed commit range with one planted UI regression; CI asks the agent to find that commit (without telling it the answer) and checks the result.
