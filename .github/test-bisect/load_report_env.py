#!/usr/bin/env python3
"""Load per-cell report artifacts safely into GITHUB_ENV (no shell `source`)."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import attempt_artifacts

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


def _synthetic_failure(app_id: str, note: str) -> dict[str, str]:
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
    markers_download_ok: bool,
) -> dict[str, tuple[Path | None, dict[str, str] | None]]:
    """
    Choose a report directory per app.

    Require the report for the latest started attempt when markers are known.
    Fallback to an older report only after marker download succeeded and no start
    was recorded for that cell.
    """
    reports = _index_dirs(report_root, run_id, REPORT_RE)
    started = _index_dirs(report_root, run_id, STARTED_RE)
    selected: dict[str, tuple[Path | None, dict[str, str] | None]] = {}
    for app_id in APP_IDS:
        _attempt, report_dir, error = attempt_artifacts.select_matching_started_attempt(
            started_attempts=started[app_id],
            artifact_attempts=reports[app_id],
            markers_download_ok=markers_download_ok,
        )
        if error:
            selected[app_id] = (None, _synthetic_failure(app_id, error))
        else:
            selected[app_id] = (report_dir if isinstance(report_dir, Path) else None, None)
    return selected


def main() -> int:
    report_root = Path(os.environ["REPORT_ROOT"])
    run_id = (os.environ.get("GITHUB_RUN_ID") or "").strip()
    github_env = Path(os.environ["GITHUB_ENV"])
    markers_outcome = (os.environ.get("DOWNLOAD_STARTED_OUTCOME") or "").strip().lower()
    markers_download_ok = markers_outcome == "success"
    if not run_id:
        print("GITHUB_RUN_ID is required", file=sys.stderr)
        return 1

    selected_root = report_root / "selected"
    selected_root.mkdir(parents=True, exist_ok=True)

    choices = select_report_dirs(
        report_root,
        run_id=run_id,
        markers_download_ok=markers_download_ok,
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
