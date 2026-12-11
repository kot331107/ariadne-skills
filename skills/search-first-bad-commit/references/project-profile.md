# Resolving the project profile

Used by `search-first-bad-commit`: once in Prerequisites, and again in Step B whenever the files a value came from change between commits. The build file's *Values to resolve* section says **which** values to find; this file says **how** to find them.

**Take every value from the project itself; the build file's defaults are only fallbacks.** Look in this order:
1. The project's docs for developers and agents: `CLAUDE.md`, `AGENTS.md`, `README*`, `CONTRIBUTING*`, `docs/`.
2. The project's own scripts (`package.json` scripts, Makefiles, `scripts/`, Fastlane lanes). They already wrap env vars, flags and setup steps, so prefer running them over the raw commands they call.
3. CI config (`.github/workflows/`, `eas.json`, other CI files): the exact install and build commands CI uses, including flags and env vars.
4. Tool-version files (the build file lists which ones matter).

Ask the user only for what none of these answer. Write each value, and the files it came from, to the `profile` section of the state file, with `resolved_at` = the current commit.

## Toolchain
Old commits can need older tools (the build file lists which: Node, Xcode, JDK, …). Switch with the version manager the project uses, and apply the version **in the same command line** as every command that needs it, since shells may not persist between commands. If a required version isn't installed, ask the user; don't install toolchains or change global setup unprompted.

## When the setup changes across the range
The profile can differ between commits: a new install script, a toolchain bump, a different dependency manager. Step B re-resolves it whenever its source files change, and the build file's *Traps* cover switches that need extra steps.

If useful, also cache the resolved values wherever your agent persists project notes/memory (not in the skill files) so a later run can skip the questions.
