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
REPORT_RE = re.compile(
    r"^test-bisect-report-(?P<app>expo_rn|android_native)-(?P<run_id>\d+)-(?P<attempt>\d+)$"
)
STARTED_RE = re.compile(
    r"^test-bisect-started-(?P<app>expo_rn|android_native)-(?P<run_id>\d+)-(?P<attempt>\d+)$"
)
OUTCOME_KEYS = ("paths_outcome", "agent_outcome", "verify_outcome")
PREFIX = {
    "expo_rn": "EXPO_RN",
    "android_native": "ANDROID_NATIVE",
}
PLATFORM_JSON = {
    "expo_rn": "test-bisect-expo-rn.json",
    "android_native": "test-bisect-android-native.json",
}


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


def _index_dirs(report_root: Path, run_id: str, pattern: re.Pattern[str]) -> dict[str, dict[int, Path]]:
    """Map app_id → {attempt: path} for artifact directories matching pattern."""
    found: dict[str, dict[int, Path]] = {app: {} for app in APP_IDS}
    if not report_root.is_dir():
        return found
    for child in report_root.iterdir():
        if not child.is_dir():
            continue
        match = pattern.match(child.name)
        if not match or match.group("run_id") != run_id:
            continue
        app = match.group("app")
        attempt = int(match.group("attempt"))
        found[app][attempt] = child
    return found


def _latest(attempts: dict[int, Path]) -> tuple[int, Path] | None:
    if not attempts:
        return None
    attempt = max(attempts)
    return attempt, attempts[attempt]


def _missing_current_attempt_outcomes(app_id: str, current_attempt: int) -> dict[str, str]:
    """Mark a cell as error when this attempt started but produced no report artifact."""
    note = (
        f"matrix leg started on attempt {current_attempt} but no report artifact was uploaded "
        f"(timed out or failed before staging); refusing to reuse an older pass"
    )
    print(f"error: {app_id}: {note}", file=sys.stderr)
    return {
        "paths_outcome": "failure",
        "agent_outcome": "failure",
        "verify_outcome": "failure",
        "argent_detail": note,
    }


def select_report_dirs(
    report_root: Path,
    *,
    run_id: str,
    current_attempt: int,
) -> dict[str, tuple[Path | None, dict[str, str] | None]]:
    """
    Choose a report directory per app.

    If a started marker exists for the current attempt, only that attempt's report
    may be used; missing report → synthetic failure (no stale pass).
    Otherwise fall back to the latest report across attempts (cell not re-run).
    """
    reports = _index_dirs(report_root, run_id, REPORT_RE)
    started = _index_dirs(report_root, run_id, STARTED_RE)
    selected: dict[str, tuple[Path | None, dict[str, str] | None]] = {}
    for app_id in APP_IDS:
        if current_attempt in started[app_id]:
            report_dir = reports[app_id].get(current_attempt)
            if report_dir is None:
                selected[app_id] = (None, _missing_current_attempt_outcomes(app_id, current_attempt))
            else:
                selected[app_id] = (report_dir, None)
            continue
        latest = _latest(reports[app_id])
        selected[app_id] = (latest[1], None) if latest else (None, None)
    return selected


def main() -> int:
    report_root = Path(os.environ["REPORT_ROOT"])
    run_id = (os.environ.get("GITHUB_RUN_ID") or "").strip()
    github_env = Path(os.environ["GITHUB_ENV"])
    current_attempt = int((os.environ.get("GITHUB_RUN_ATTEMPT") or "1").strip() or "1")
    if not run_id:
        print("GITHUB_RUN_ID is required", file=sys.stderr)
        return 1

    selected_root = report_root / "selected"
    selected_root.mkdir(parents=True, exist_ok=True)

    choices = select_report_dirs(
        report_root, run_id=run_id, current_attempt=current_attempt
    )
    print(
        "Selected report dirs: "
        + str({app: (str(path) if path else None) for app, (path, _syn) in choices.items()})
    )

    env_lines: list[str] = []
    for app_id in APP_IDS:
        prefix = PREFIX[app_id]
        artifact_dir, synthetic = choices[app_id]
        outcomes: dict[str, str] = {
            "paths_outcome": "",
            "agent_outcome": "",
            "verify_outcome": "",
        }
        dst_json = selected_root / PLATFORM_JSON[app_id]

        if synthetic is not None:
            outcomes = {key: synthetic.get(key, "") for key in OUTCOME_KEYS}
            payload = {
                "platform": app_id,
                "status": "fail",
                "argent_ok": False,
                "sha_ok": False,
                "argent_detail": synthetic.get("argent_detail", ""),
                "reported": None,
            }
            dst_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
            env_lines.append(f"TEST_BISECT_{prefix}_JSON={dst_json}")
        elif artifact_dir is not None:
            outcomes_path = artifact_dir / f"outcomes-{app_id}.json"
            if outcomes_path.is_file():
                outcomes.update(_parse_outcomes(outcomes_path))
            src_json = artifact_dir / PLATFORM_JSON[app_id]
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
