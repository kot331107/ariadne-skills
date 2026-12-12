#!/usr/bin/env bash
# Runs inside reactivecircus/android-emulator-runner after the emulator is ready.
set -euo pipefail

SKILL_DIR="${SKILL_DIR:?}"
FIXTURE_ROOT="${FIXTURE_ROOT:?}"
CULPRIT_FILE="${CULPRIT_FILE:?}"
TRACE_FILE="${TRACE_FILE:?}"
PROMPT_TEMPLATE="${PROMPT_TEMPLATE:?}"
EXPO_GO_APK="${EXPO_GO_APK:?}"
GEMINI_MODEL="${GEMINI_MODEL:-gemini-3.5-flash-lite}"

mkdir -p "$(dirname "$CULPRIT_FILE")" "$(dirname "$TRACE_FILE")"
rm -f "$CULPRIT_FILE"

# Emulator UI setup
adb wait-for-device
adb shell settings put global window_animation_scale 0 || true
adb shell settings put global transition_animation_scale 0 || true
adb shell settings put global animator_duration_scale 0 || true

echo "Installing Expo Go from ${EXPO_GO_APK}"
adb install -r "$EXPO_GO_APK"

# Gemini + Argent MCP config outside both checkouts
mkdir -p "${HOME}/.gemini"
cat > "${HOME}/.gemini/settings.json" <<'EOF'
{
  "mcpServers": {
    "argent": {
      "command": "argent",
      "args": ["mcp"]
    }
  }
}
EOF

PROMPT_FILE="$(mktemp "${RUNNER_TEMP:-/tmp}/mobile-bisect-prompt.XXXXXX.md")"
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

PROMPT="$(cat "$PROMPT_FILE")"
cd "$FIXTURE_ROOT"

export GEMINI_CLI_TRUST_WORKSPACE=true
export GEMINI_MODEL

set +e
gemini \
  --approval-mode yolo \
  --output-format stream-json \
  --prompt "$PROMPT" \
  >"$TRACE_FILE" \
  2>"${TRACE_FILE}.stderr"
gemini_status=$?
set -e

echo "Gemini exit status: ${gemini_status}"
exit "$gemini_status"
