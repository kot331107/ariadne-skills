#!/usr/bin/env python3
"""Verify Cursor CLI stream-json shows Argent exercised and checked the Depth counter."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

# Tools that can execute the counter interaction (not record-only / read-only).
TAP_MARKERS = (
    "gesture-tap",
    "button",
)
SEQUENCE_MARKERS = ("run-sequence",)
EXECUTE_MARKERS = ("e2e-execute",)

# Tools whose results can expose a UI tree / labels before a coordinate tap.
TREE_MARKERS = (
    "describe",
    "screenshot",
    "await-ui-element",
    "gesture-tap",
    "run-sequence",
    "e2e-execute",
)

# Recording helpers: not executions, but they capture flow contents for later e2e-execute.
FLOW_RECORD_MARKERS = (
    "e2e-add-step",
    "e2e-start-recording",
    "e2e-finish-recording",
    "e2e-add-echo",
    "e2e-add-script",
    "e2e-set-vars",
)

# Tools that can observe Depth value after an interaction.
OBSERVE_MARKERS = (
    "describe",
    "screenshot",
    "await-ui-element",
    "gesture-tap",
    "run-sequence",
    "e2e-execute",
)

INCREMENT_LABEL = "Depth increment"
VALUE_LABEL = "Depth value"
DEFAULT_APP_PACKAGE = "com.ariadne.expoapp"
DEFAULT_PLATFORM = "expo_rn"
# Backward-compatible alias for unit tests.
APP_PACKAGE = DEFAULT_APP_PACKAGE
EXPO_GO_PACKAGE = "host.exp.exponent"


def app_package() -> str:
    return (os.environ.get("TEST_BISECT_APP_PACKAGE") or "").strip() or DEFAULT_APP_PACKAGE


def platform_id() -> str:
    return (os.environ.get("TEST_BISECT_PLATFORM") or "").strip() or DEFAULT_PLATFORM
LAUNCH_MARKERS = (
    "launch-app",
    "restart-app",
    "reinstall-app",
)
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
# Exact quoted accessibility label only — not Activity copy that merely mentions the phrase.
# Legacy: button "Depth increment" (x,y,w,h) tap=(tx,ty)
# android-devtools: Button "Depth increment" [clickable] @(tx,ty)
# iOS accessibility: AXButton "Depth increment" @(tx,ty)
# Compose (Argent): View "Depth increment" @(tx,ty) — not the combined parent
#   View "Depth increment / 0 / Depth value / …" label.
ELEMENT_LINE_RE = re.compile(
    rf'(?P<line>[^\n]*"{re.escape(INCREMENT_LABEL)}"[^\n]*)',
)
# @(x,y) hit targets must be the control whose accessibility label is exactly the quote.
AT_LABEL_RE = re.compile(
    rf'(?i)\b(?:AXButton|Button|View)\s+"{re.escape(INCREMENT_LABEL)}"(?:\s|\[|\(|@|$)'
)
FRAME_RE = re.compile(
    r"\((?P<x>-?\d+(?:\.\d+)?),(?P<y>-?\d+(?:\.\d+)?),"
    r"(?P<w>-?\d+(?:\.\d+)?),(?P<h>-?\d+(?:\.\d+)?)\)"
)
TAP_POINT_RE = re.compile(
    r"tap=\((?P<x>-?\d+(?:\.\d+)?),(?P<y>-?\d+(?:\.\d+)?)\)"
)
# Center/tap point used by current Argent nested trees.
AT_POINT_RE = re.compile(
    r"@\((?P<x>-?\d+(?:\.\d+)?),(?P<y>-?\d+(?:\.\d+)?)\)"
)
# Also accept the looser frame=[x,y,w,h] form used in some dumps/tests.
FRAME_BRACKET_RE = re.compile(
    r"frame=\[(?P<x>-?\d+(?:\.\d+)?),\s*(?P<y>-?\d+(?:\.\d+)?),"
    r"\s*(?P<w>-?\d+(?:\.\d+)?),\s*(?P<h>-?\d+(?:\.\d+)?)\]"
)
POINT_EPS = 0.02


def _dump(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    try:
        return json.dumps(value, default=str)
    except TypeError:
        return str(value)


def _collect_text_blocks(value: object, out: list[str]) -> None:
    """Pull human text out of MCP payloads without JSON-escaping newlines."""
    if value is None or isinstance(value, bool):
        return
    if isinstance(value, str):
        stripped = value.strip()
        if stripped[:1] in "{[":
            try:
                parsed = json.loads(value)
            except json.JSONDecodeError:
                out.append(value)
                return
            _collect_text_blocks(parsed, out)
            return
        out.append(value)
        return
    if isinstance(value, list):
        for item in value:
            _collect_text_blocks(item, out)
        return
    if isinstance(value, dict):
        # Prefer explicit text blocks (MCP content[].text) so newlines stay real.
        text_val = value.get("text")
        if isinstance(text_val, str):
            out.append(text_val)
        elif isinstance(text_val, dict):
            _collect_text_blocks(text_val, out)
        content = value.get("content")
        if content is not None:
            _collect_text_blocks(content, out)
        for key in ("output", "description", "message", "result", "toolResult"):
            if key in value and key != "text":
                _collect_text_blocks(value.get(key), out)
        return


def extract_tool_result_text(value: object) -> str:
    """
    Flatten a tool_result payload to plain text with real newlines.

    Structured MCP results often look like {"content":[{"type":"text","text":"...\\n..."}]}.
    JSON-serializing that turns newlines into literal \\n and collapses the tree onto one
    line, so frame parsing would bind Depth increment to the first control's frame.
    """
    blocks: list[str] = []
    _collect_text_blocks(value, blocks)
    if blocks:
        return "\n".join(blocks)
    return _dump(value)


def matches_any(name: str, markers: tuple[str, ...]) -> bool:
    lowered = name.lower()
    return any(marker in lowered for marker in markers)


def blob_has(blob: str, label: str) -> bool:
    return label in blob


def _as_float(value: object) -> float | None:
    try:
        if value is None or isinstance(value, bool):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def extract_tap_point(params: object) -> tuple[float, float] | None:
    """Return (x, y) from gesture-tap style params, including nested run-sequence steps."""
    if not isinstance(params, dict):
        return None
    x = _as_float(params.get("x"))
    y = _as_float(params.get("y"))
    if x is not None and y is not None:
        return x, y

    # run-sequence: look for a nested gesture-tap step.
    steps = params.get("steps") or params.get("actions") or params.get("sequence")
    if isinstance(steps, list):
        for step in steps:
            if not isinstance(step, dict):
                continue
            step_name = str(step.get("tool") or step.get("name") or step.get("command") or "")
            step_args = step.get("args") or step.get("parameters") or step
            if matches_any(step_name, TAP_MARKERS) or (
                "x" in step_args and "y" in step_args
            ):
                point = extract_tap_point(step_args)
                if point is not None:
                    return point
    return None


def params_target_increment(params: object) -> bool:
    """True when params explicitly select Depth increment (not bare coordinates)."""
    blob = _dump(params)
    if not blob_has(blob, INCREMENT_LABEL):
        return False
    # Coordinate-only payloads sometimes echo nearby labels in unrelated fields;
    # require a selector-like mention, not only a free-floating label next to x/y.
    if isinstance(params, dict):
        for key in ("text", "label", "name", "selector", "accessibilityLabel"):
            if key in params and blob_has(_dump(params.get(key)), INCREMENT_LABEL):
                return True
        selector = params.get("selector")
        if isinstance(selector, dict) and blob_has(_dump(selector), INCREMENT_LABEL):
            return True
        # run-sequence: nested await/tap steps may carry selector.text.
        steps = params.get("steps") or params.get("actions") or params.get("sequence")
        if isinstance(steps, list):
            for step in steps:
                if not isinstance(step, dict):
                    continue
                step_args = step.get("args") or step.get("parameters")
                if step_args is not None and params_target_increment(step_args):
                    return True
    return blob_has(blob, INCREMENT_LABEL) and extract_tap_point(params) is None


class IncrementTarget:
    __slots__ = ("x", "y", "w", "h", "tap_x", "tap_y")

    def __init__(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        tap_x: float | None = None,
        tap_y: float | None = None,
    ) -> None:
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.tap_x = tap_x
        self.tap_y = tap_y

    def contains(self, px: float, py: float) -> bool:
        if (
            self.tap_x is not None
            and self.tap_y is not None
            and abs(px - self.tap_x) <= POINT_EPS
            and abs(py - self.tap_y) <= POINT_EPS
        ):
            return True
        return (
            self.x - POINT_EPS <= px <= self.x + self.w + POINT_EPS
            and self.y - POINT_EPS <= py <= self.y + self.h + POINT_EPS
        )


def parse_increment_targets(blob: str) -> list[IncrementTarget]:
    targets: list[IncrementTarget] = []
    for match in ELEMENT_LINE_RE.finditer(blob):
        line = match.group("line")
        frame = FRAME_RE.search(line) or FRAME_BRACKET_RE.search(line)
        at_point = AT_POINT_RE.search(line)
        tap = TAP_POINT_RE.search(line) or at_point
        tap_x = float(tap.group("x")) if tap else None
        tap_y = float(tap.group("y")) if tap else None
        if frame is not None:
            x, y, w, h = (float(frame.group(k)) for k in ("x", "y", "w", "h"))
        elif tap_x is not None and tap_y is not None and at_point is not None:
            # Center-only targets require Button/View "Depth increment", not Activity prose
            # or Compose's combined parent accessibility string.
            if AT_LABEL_RE.search(line) is None:
                continue
            x, y, w, h = tap_x, tap_y, 0.0, 0.0
        else:
            continue
        targets.append(IncrementTarget(x, y, w, h, tap_x, tap_y))
    return targets


def flow_identity(params: object, result_blob: str = "") -> str | None:
    """Normalize e2e flow identity from name or path."""
    if isinstance(params, dict):
        name = params.get("name")
        if isinstance(name, str) and name.strip():
            return name.strip()
        for key in ("e2e_test_path", "e2e_test_file", "path", "savedTo"):
            raw = params.get(key)
            if isinstance(raw, str) and raw.strip():
                return Path(raw.strip()).stem
    # Results from start/finish recording often include savedTo / e2eTestFile.
    for key in ("savedTo", "e2eTestFile", "path", "e2e_test_path"):
        match = re.search(rf'"{key}"\s*:\s*"([^"]+)"', result_blob)
        if match:
            return Path(match.group(1)).stem
    match = re.search(r"\.argent/(?:e2e|flows)/([^/\"\s]+)\.ya?ml", result_blob)
    if match:
        return match.group(1)
    return None


def parse_args_field(params: object) -> object:
    """e2e-add-step passes tool args as a JSON string under args."""
    if not isinstance(params, dict):
        return None
    raw = params.get("args")
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw
    if isinstance(raw, dict):
        return raw
    return None


def step_targets_increment(params: object, result_blob: str, targets: list[IncrementTarget]) -> bool:
    """Whether a recorded e2e-add-step is about Depth increment."""
    if blob_has(_dump(params), INCREMENT_LABEL) or blob_has(result_blob, INCREMENT_LABEL):
        return True
    args = parse_args_field(params)
    if params_target_increment(args):
        return True
    point = extract_tap_point(args) if args is not None else None
    if point is not None and any(t.contains(*point) for t in targets):
        return True
    command = ""
    if isinstance(params, dict):
        command = str(params.get("command") or "")
    if matches_any(command, TAP_MARKERS) and point is not None:
        return any(t.contains(*point) for t in targets)
    return False


def _cursor_tool_bodies(tool_call: object) -> list[tuple[str, dict[str, Any]]]:
    if not isinstance(tool_call, dict):
        return []
    bodies: list[tuple[str, dict[str, Any]]] = []
    function = tool_call.get("function")
    if isinstance(function, dict):
        bodies.append(
            (
                str(function.get("name") or "function"),
                {
                    "args": function.get("arguments")
                    if "arguments" in function
                    else function.get("args")
                },
            )
        )
    for key, body in tool_call.items():
        if isinstance(key, str) and key.endswith("ToolCall") and isinstance(body, dict):
            bodies.append((key, body))
    return bodies


def _cursor_mcp_name_params(body: dict[str, Any]) -> tuple[str, object]:
    args = body.get("args")
    if not isinstance(args, dict):
        return str(body.get("name") or "mcp"), args
    name = str(args.get("toolName") or args.get("name") or "mcp")
    if "args" in args:
        return name, args.get("args")
    if "arguments" in args:
        return name, args.get("arguments")
    return name, args


def _cursor_mcp_is_argent(body: dict[str, Any]) -> bool:
    """True when Cursor attributes this MCP call to the Argent server."""
    args = body.get("args")
    if not isinstance(args, dict):
        return False
    for key in ("providerIdentifier", "serverIdentifier"):
        raw = args.get(key)
        if not isinstance(raw, str):
            continue
        provider = raw.strip().lower()
        if not provider:
            continue
        # Exact server name from mcp.json, or a namespaced form like user-argent.
        if provider == "argent" or provider.endswith("-argent") or provider.endswith("/argent"):
            return True
    return False


def _cursor_result_succeeded(result: object) -> bool:
    """Require an explicit success outcome; missing/pending results do not count."""
    if not isinstance(result, dict):
        return False
    success = result.get("success")
    if not isinstance(success, dict):
        return False
    return not bool(success.get("isError"))


def _cursor_result_output(result: object) -> object:
    if not isinstance(result, dict):
        return result
    return result.get("success")


def _task_conversation_steps(body: dict[str, Any]) -> list[object]:
    """Nested tool calls only from a successful task result (never bare pending steps)."""
    result = body.get("result")
    if not isinstance(result, dict):
        return []
    success = result.get("success")
    if not isinstance(success, dict):
        return []
    steps = success.get("conversationSteps")
    return steps if isinstance(steps, list) else []


def params_target_app_package(params: object, package: str) -> bool:
    """True when launch-style params target the given Android package / bundle id."""
    if not isinstance(params, dict):
        return blob_has(_dump(params), package)
    for key in ("bundleId", "bundle_id", "package", "packageName", "appId"):
        raw = params.get(key)
        if isinstance(raw, str) and raw.strip() == package:
            return True
    return blob_has(_dump(params), package)


def parse_trace(path: Path) -> tuple[bool, str]:
    if not path.is_file():
        return False, f"missing Cursor CLI trace: {path}"

    package = app_package()
    pending: dict[str, dict[str, Any]] = {}
    increment_targets: list[IncrementTarget] = []
    increment_flows: set[str] = set()
    launched_dev_build = False
    interacted = False
    observed_after = False
    launch_detail = f"no successful Argent launch of {package}"
    interact_detail = "no successful Argent execution of Depth increment"
    observe_detail = "no successful Argent check of Depth value after the interaction"

    def apply_call(name: str, params: object, output: object) -> None:
        nonlocal launched_dev_build, interacted, observed_after
        nonlocal launch_detail, interact_detail, observe_detail, increment_targets
        params_blob = _dump(params)
        # Keep newlines from content[].text; do not JSON-escape the tree into one line.
        result_blob = extract_tool_result_text(output)
        combined = f"{params_blob}\n{result_blob}"

        # Target app must be launched (never Expo Go alone for the Expo cell).
        if matches_any(name, LAUNCH_MARKERS):
            if params_target_app_package(params, package):
                launched_dev_build = True
                launch_detail = f"launched {package} via {name!r}"
            elif params_target_app_package(params, EXPO_GO_PACKAGE):
                launch_detail = (
                    f"saw {name!r} for {EXPO_GO_PACKAGE}, "
                    f"expected {package}"
                )

        # Refresh Depth increment hit-targets from the latest UI tree dump.
        if matches_any(name, TREE_MARKERS):
            found = parse_increment_targets(result_blob)
            if not found:
                found = parse_increment_targets(combined)
            if found:
                increment_targets = found

        # Bind Depth increment / launch steps to a specific recorded flow identity.
        if matches_any(name, FLOW_RECORD_MARKERS):
            identity = flow_identity(params, result_blob)
            if identity and matches_any(name, ("e2e-add-step",)):
                if step_targets_increment(params, result_blob, increment_targets):
                    increment_flows.add(identity)
                command = ""
                if isinstance(params, dict):
                    command = str(params.get("command") or "")
                step_args = parse_args_field(params)
                if matches_any(command, LAUNCH_MARKERS) and params_target_app_package(
                    step_args if step_args is not None else params,
                    package,
                ):
                    launched_dev_build = True
                    launch_detail = (
                        f"recorded {command!r} for {package} in flow {identity!r}"
                    )
            # start/finish alone do not mark the flow; steps do.

        # Replaying a flow that recorded a launch of the target app counts.
        if matches_any(name, EXECUTE_MARKERS) and launched_dev_build is False:
            identity = flow_identity(params, result_blob)
            if identity and (
                params_target_app_package(params, package)
                or blob_has(combined, package)
            ):
                launched_dev_build = True
                launch_detail = f"executed flow {identity!r} targeting {package}"

        # Direct taps / sequences aimed at the control.
        if matches_any(name, TAP_MARKERS + SEQUENCE_MARKERS):
            if params_target_increment(params):
                interacted = True
                interact_detail = f"executed {name!r} targeting {INCREMENT_LABEL}"
            else:
                point = extract_tap_point(params)
                if point is not None and any(t.contains(*point) for t in increment_targets):
                    interacted = True
                    interact_detail = (
                        f"executed {name!r} at {point[0]:.3f},{point[1]:.3f} "
                        f"inside {INCREMENT_LABEL} frame"
                    )

        # Replay only counts when it is the same flow that recorded Depth increment steps.
        if matches_any(name, EXECUTE_MARKERS):
            identity = flow_identity(params, result_blob)
            if identity and identity in increment_flows:
                interacted = True
                interact_detail = f"executed flow {identity!r} that recorded {INCREMENT_LABEL}"
            elif params_target_increment(params):
                interacted = True
                interact_detail = f"executed {name!r} targeting {INCREMENT_LABEL}"

        # Observation counts only after a correlated execution.
        if (
            interacted
            and matches_any(name, OBSERVE_MARKERS)
            and blob_has(combined, VALUE_LABEL)
        ):
            observed_after = True
            observe_detail = f"checked {VALUE_LABEL} via {name!r} after the interaction"

    def apply_cursor_body(kind: str, body: dict[str, Any]) -> None:
        if kind == "taskToolCall":
            # Only walk nested conversation once the task itself succeeded.
            if not _cursor_result_succeeded(body.get("result")):
                return
            for step in _task_conversation_steps(body):
                if not isinstance(step, dict):
                    continue
                nested = step.get("toolCall") or step.get("tool_call")
                for nested_kind, nested_body in _cursor_tool_bodies(nested):
                    apply_cursor_body(nested_kind, nested_body)
            return
        if kind != "mcpToolCall":
            return
        if not _cursor_mcp_is_argent(body):
            return
        result = body.get("result")
        if not _cursor_result_succeeded(result):
            return
        name, params = _cursor_mcp_name_params(body)
        apply_call(name, params, _cursor_result_output(result))

    for lineno, raw in enumerate(path.read_text(errors="replace").splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue

        etype = event.get("type")
        if etype == "tool_use":
            tool_id = str(
                event.get("tool_id")
                or event.get("id")
                or event.get("tool_use_id")
                or f"line-{lineno}"
            )
            name = str(event.get("tool_name") or event.get("name") or "")
            params = event.get("parameters")
            if params is None:
                params = event.get("input")
            if params is None:
                params = event.get("args")
            pending[tool_id] = {"name": name, "params": params}
            continue

        if etype == "tool_result":
            tool_id = str(
                event.get("tool_id") or event.get("tool_use_id") or event.get("id") or ""
            )
            call = pending.pop(tool_id, None) if tool_id else None
            if call is None:
                continue
            status = str(event.get("status") or "").lower()
            failed = bool(event.get("is_error")) or status in ("error", "failed", "failure")
            if failed:
                continue
            output = event.get("output")
            if output is None:
                output = event.get("content")
            apply_call(call["name"], call["params"], output)
            continue

        if etype != "tool_call":
            continue

        call_id = str(event.get("call_id") or f"line-{lineno}")
        subtype = str(event.get("subtype") or "")
        for kind, body in _cursor_tool_bodies(event.get("tool_call")):
            key = f"{call_id}:{kind}"
            if subtype == "started":
                # Track for pairing only; never count a call until a successful result lands.
                pending[key] = True
                continue
            if subtype != "completed":
                continue
            pending.pop(key, None)
            apply_cursor_body(kind, body)

    if launched_dev_build and interacted and observed_after:
        return True, f"{launch_detail}; {interact_detail}; {observe_detail}"
    details = [launch_detail, interact_detail, observe_detail]
    if not launched_dev_build and not interacted and not observed_after:
        return False, "; ".join(details)
    missing: list[str] = []
    if not launched_dev_build:
        missing.append(launch_detail)
    if not interacted:
        missing.append(interact_detail)
    if not observed_after:
        missing.append(observe_detail)
    return False, "; ".join(missing)


def read_reported_sha(path: Path) -> tuple[str | None, str]:
    if not path.is_file():
        return None, f"missing culprit file: {path}"
    text = path.read_text().strip()
    if not SHA_RE.fullmatch(text):
        return None, "culprit file is not a 40-char lowercase SHA"
    return text, "ok"


PLATFORM_SUMMARY_LABELS = {
    "expo_rn": "Expo Development Build on Android",
    "android_native": "Android native on Android",
    "kmp": "KMP on Android",
    "ios_native": "Native iOS on iOS",
}


def platform_summary_label(platform: str) -> str:
    return PLATFORM_SUMMARY_LABELS.get(platform, platform or "unknown")


def write_summary(
    summary_path: Path,
    *,
    platform: str,
    argent_ok: bool,
    argent_detail: str,
    reported: str | None,
    overall_ok: bool,
) -> None:
    reported_value = "_(missing)_"
    if reported:
        reported_value = "_(present)_" if platform == "ios_native" else f"`{reported}`"
    lines = [
        "### test-bisect",
        "",
        f"- Platform: {platform_summary_label(platform)}",
        f"- Argent counter check: {'pass' if argent_ok else 'fail'} ({argent_detail})",
        f"- Reported SHA: {reported_value}",
        f"- Result: {'pass' if overall_ok else 'fail'}",
        "",
    ]
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with summary_path.open("a", encoding="utf-8") as handle:
        handle.write("\n".join(lines))


def write_platform_result(
    path: Path,
    *,
    platform: str,
    overall_ok: bool,
    argent_ok: bool,
    argent_detail: str,
    reported: str | None,
    sha_ok: bool,
) -> None:
    payload = {
        "platform": platform,
        "status": "pass" if overall_ok else "fail",
        "argent_ok": argent_ok,
        "sha_ok": sha_ok,
        "argent_detail": argent_detail,
        "reported": reported,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _truthy_env(name: str) -> bool:
    return (os.environ.get(name) or "").strip().lower() in ("1", "true", "yes")


def main() -> int:
    trace_path = Path(os.environ["TEST_BISECT_TRACE"])
    culprit_path = Path(os.environ["TEST_BISECT_CULPRIT_FILE"])
    # Bisect job: Argent evidence only (no expected-SHA secret on that runner).
    argent_only = _truthy_env("TEST_BISECT_ARGENT_ONLY")
    expected = (os.environ.get("TEST_BISECT_EXPECTED_SHA") or "").strip().lower()
    summary_path = Path(os.environ.get("GITHUB_STEP_SUMMARY", "/dev/null"))
    platform_json = (os.environ.get("TEST_BISECT_PLATFORM_JSON") or "").strip()
    platform = platform_id()

    argent_ok, argent_detail = parse_trace(trace_path)
    reported, reported_detail = read_reported_sha(culprit_path)

    sha_ok = False
    sha_suffix = f": {reported}" if reported and platform != "ios_native" else ""
    if argent_only:
        if reported is None:
            print(reported_detail, file=sys.stderr)
        else:
            print(f"reported SHA present{sha_suffix}")
    elif not expected:
        print("TEST_BISECT_EXPECTED_SHA is not set", file=sys.stderr)
    elif reported is None:
        print(reported_detail, file=sys.stderr)
    elif reported != expected:
        print(f"reported SHA does not match expected{sha_suffix}", file=sys.stderr)
    else:
        sha_ok = True
        print(f"reported SHA matches{sha_suffix}")

    if not argent_ok:
        print(f"Argent trace check failed: {argent_detail}", file=sys.stderr)
        if argent_only:
            print(
                "Bisect job is red so Re-run failed jobs re-runs the agent "
                "(not only verify).",
                file=sys.stderr,
            )
    else:
        print(f"Argent trace check passed: {argent_detail}")

    overall_ok = (
        (argent_ok and reported is not None) if argent_only else (argent_ok and sha_ok)
    )
    write_summary(
        summary_path,
        platform=platform,
        argent_ok=argent_ok,
        argent_detail=argent_detail,
        reported=reported,
        overall_ok=overall_ok,
    )
    if platform_json:
        write_platform_result(
            Path(platform_json),
            platform=platform,
            overall_ok=overall_ok,
            argent_ok=argent_ok,
            argent_detail=argent_detail,
            reported=None if platform == "ios_native" else reported,
            sha_ok=sha_ok,
        )
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
