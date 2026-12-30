#!/usr/bin/env bash
# Runs inside reactivecircus/android-emulator-runner after the emulator is ready.
set -euo pipefail

SKILL_DIR="${SKILL_DIR:?}"
FIXTURE_ROOT="${FIXTURE_ROOT:?}"
CULPRIT_FILE="${CULPRIT_FILE:?}"
TRACE_FILE="${TRACE_FILE:?}"
PROMPT_TEMPLATE="${PROMPT_TEMPLATE:?}"
# Standard (non-Fast) Composer 2.5. Default CLI mode is agent, not plan/ask.
CURSOR_MODEL="${CURSOR_MODEL:-composer-2.5[fast=false]}"

export PATH="${HOME}/.local/bin:${HOME}/.cursor/bin:${PATH}"

mkdir -p "$(dirname "$CULPRIT_FILE")" "$(dirname "$TRACE_FILE")"
rm -f "$CULPRIT_FILE"

# Device UI setup. Android emulator jobs wait for adb; iOS jobs boot a simulator first.
DEVICE_PLATFORM="${DEVICE_PLATFORM:-android}"
if [[ "${DEVICE_PLATFORM}" != "ios" ]]; then
  adb wait-for-device
  adb shell settings put global window_animation_scale 0 || true
  adb shell settings put global transition_animation_scale 0 || true
  adb shell settings put global animator_duration_scale 0 || true
fi

# Cursor CLI + Argent MCP (user-level, outside both checkouts)
mkdir -p "${HOME}/.cursor/skills"
rm -rf "${HOME}/.cursor/skills/search-first-bad-commit"
cp -R "$SKILL_DIR" "${HOME}/.cursor/skills/search-first-bad-commit"

cat > "${HOME}/.cursor/mcp.json" <<'EOF'
{
  "mcpServers": {
    "argent": {
      "type": "stdio",
      "command": "argent",
      "args": ["mcp"]
    }
  }
}
EOF

PROMPT_FILE="$(mktemp "${RUNNER_TEMP:-/tmp}/test-bisect-prompt.XXXXXX")"
export SKILL_DIR FIXTURE_ROOT CULPRIT_FILE
GOOD_BOUND="${GOOD_BOUND:-}"
BAD_BOUND="${BAD_BOUND:-}"
export GOOD_BOUND BAD_BOUND
python3 - "$PROMPT_TEMPLATE" "$PROMPT_FILE" <<'PY'
import os
import pathlib
import subprocess
import sys

def rev_parse(repo: str, ref: str) -> str:
    peeled = ref if ref.endswith("^{commit}") else f"{ref}^{{commit}}"
    return subprocess.check_output(
        ["git", "-C", repo, "rev-parse", "--verify", peeled],
        text=True,
    ).strip()

template = pathlib.Path(sys.argv[1]).read_text()
out = pathlib.Path(sys.argv[2])
fixture_root = os.environ["FIXTURE_ROOT"]
replacements = {
    "{{SKILL_DIR}}": os.environ["SKILL_DIR"],
    "{{FIXTURE_ROOT}}": fixture_root,
    "{{CULPRIT_FILE}}": os.environ["CULPRIT_FILE"],
}
good_bound = (os.environ.get("GOOD_BOUND") or "").strip()
bad_bound = (os.environ.get("BAD_BOUND") or "").strip()
if good_bound:
    replacements["{{GOOD_COMMIT}}"] = rev_parse(fixture_root, good_bound)
    replacements["{{GOOD_BOUND}}"] = good_bound
if bad_bound:
    replacements["{{BAD_COMMIT}}"] = rev_parse(fixture_root, bad_bound)
    replacements["{{BAD_BOUND}}"] = bad_bound
text = template
for key, value in replacements.items():
    text = text.replace(key, value)
out.write_text(text)
PY

if command -v cursor-agent >/dev/null 2>&1; then
  AGENT_BIN=cursor-agent
elif command -v agent >/dev/null 2>&1; then
  AGENT_BIN=agent
else
  echo "cursor-agent / agent is not on PATH" >&2
  exit 127
fi

"$AGENT_BIN" --version || true
echo "Using ${AGENT_BIN} model=${CURSOR_MODEL}"

cd "$FIXTURE_ROOT"

# Keep the full CI prompt off argv. Process listings that include Metro/Expo
# command text can match a later `pkill -f` and SIGTERM this CLI.
PROMPT_INSTRUCTION="Read the prompt file at ${PROMPT_FILE} in full and carry out that CI bisect. Follow it exactly."

set +e
"$AGENT_BIN" \
  --print \
  --force \
  --trust \
  --approve-mcps \
  --sandbox disabled \
  --model "$CURSOR_MODEL" \
  --output-format stream-json \
  -- \
  "$PROMPT_INSTRUCTION" \
  >"$TRACE_FILE" \
  2>"${TRACE_FILE}.stderr"
agent_status=$?
set -e

echo "Cursor CLI exit status: ${agent_status}"
exit "$agent_status"
