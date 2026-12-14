#!/usr/bin/env python3
"""Load per-cell report artifacts safely into GITHUB_ENV (no shell `source`)."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ALLOWED_OUTCOMES = frozenset({"success", "failure", "cancelled", "skipped"})
APP_IDS = ("expo_rn", "android_native")
ARTIFACT_RE = re.compile(
    r"^test-bisect-report-(?P<app>expo_rn|android_native)-(?P<run_id>\d+)-(?P<attempt>\d+)$"
)
OUTCOME_KEYS = ("paths_outcome", "agent_outcome", "verify_outcome")


def _parse_outcomes(path: Path) -> dict[str, str]:
    """Parse outcomes JSON and return only allowlisted step statuses."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"warning: ignoring invalid outcomes file {path}: {exc}", file=sys.stderr)
        return {}
    if not isinstance(data, dict):
        print(f"warning: ignoring non-object outcomes file {path}", file=sys.stderr)
        return {}
    cleaned: dict[str, str] = {}
    for key in OUTCOME_KEYS:
        raw = data.get(key)
        if raw is None or raw == "":
            cleaned[key] = ""
            continue
        if not isinstance(raw, str):
            print(f"warning: {path} key {key!r} is not a string; dropping", file=sys.stderr)
            cleaned[key] = ""
            continue
        value = raw.strip().lower()
        if value not in ALLOWED_OUTCOMES:
            print(
                f"warning: {path} key {key!r} has disallowed value {raw!r}; dropping",
                file=sys.stderr,
            )
            cleaned[key] = ""
            continue
        cleaned[key] = value
    return cleaned


def _latest_artifact_dirs(report_root: Path, run_id: str) -> dict[str, Path]:
    """Pick the highest run_attempt directory for each app_id under report_root."""
    best: dict[str, tuple[int, Path]] = {}
    if not report_root.is_dir():
        return {}
    for child in report_root.iterdir():
        if not child.is_dir():
            continue
        match = ARTIFACT_RE.match(child.name)
        if not match:
            continue
        if match.group("run_id") != run_id:
            continue
        app = match.group("app")
        attempt = int(match.group("attempt"))
        prev = best.get(app)
        if prev is None or attempt > prev[0]:
            best[app] = (attempt, child)
    return {app: path for app, (_attempt, path) in best.items()}


def main() -> int:
    report_root = Path(os.environ["REPORT_ROOT"])
    run_id = (os.environ.get("GITHUB_RUN_ID") or "").strip()
    github_env = Path(os.environ["GITHUB_ENV"])
    if not run_id:
        print("GITHUB_RUN_ID is required", file=sys.stderr)
        return 1

    selected_root = report_root / "selected"
    selected_root.mkdir(parents=True, exist_ok=True)

    latest = _latest_artifact_dirs(report_root, run_id)
    print(f"Selected artifact dirs for run {run_id}: { {k: str(v) for k, v in latest.items()} }")

    env_lines: list[str] = []
    for app_id in APP_IDS:
        prefix = {
            "expo_rn": "EXPO_RN",
            "android_native": "ANDROID_NATIVE",
        }[app_id]
        artifact_dir = latest.get(app_id)
        outcomes: dict[str, str] = {
            "paths_outcome": "",
            "agent_outcome": "",
            "verify_outcome": "",
        }
        if artifact_dir is not None:
            outcomes_path = artifact_dir / f"outcomes-{app_id}.json"
            if outcomes_path.is_file():
                outcomes.update(_parse_outcomes(outcomes_path))
            platform_name = {
                "expo_rn": "test-bisect-expo-rn.json",
                "android_native": "test-bisect-android-native.json",
            }[app_id]
            src_json = artifact_dir / platform_name
            dst_json = selected_root / platform_name
            if src_json.is_file():
                dst_json.write_bytes(src_json.read_bytes())
            env_lines.append(f"TEST_BISECT_{prefix}_JSON={dst_json}")
        else:
            env_lines.append(f"TEST_BISECT_{prefix}_JSON=")

        env_lines.append(f"PATHS_OUTCOME_{prefix}={outcomes['paths_outcome']}")
        env_lines.append(f"AGENT_OUTCOME_{prefix}={outcomes['agent_outcome']}")
        env_lines.append(f"VERIFY_OUTCOME_{prefix}={outcomes['verify_outcome']}")

    with github_env.open("a", encoding="utf-8") as handle:
        handle.write("\n".join(env_lines) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
