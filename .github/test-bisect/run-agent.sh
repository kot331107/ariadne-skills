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
python3 - "$PROMPT_TEMPLATE" "$PROMPT_FILE" <<'PY'
import os
import pathlib
import sys

template = pathlib.Path(sys.argv[1]).read_text()
out = pathlib.Path(sys.argv[2])
replacements = {
    "{{SKILL_DIR}}": os.environ["SKILL_DIR"],
    "{{FIXTURE_ROOT}}": os.environ["FIXTURE_ROOT"],
    "{{CULPRIT_FILE}}": os.environ["CULPRIT_FILE"],
}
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
  "$(cat "$PROMPT_FILE")" \
  >"$TRACE_FILE" \
  2>"${TRACE_FILE}.stderr"
agent_status=$?
set -e

echo "Cursor CLI exit status: ${agent_status}"
exit "$agent_status"
