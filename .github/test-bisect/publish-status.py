#!/usr/bin/env python3
"""Publish the compact test-bisect status matrix to the test-bisect-status branch.

Does not modify main / README. Writes matrix.svg + meta.json for the report job
to push from the same checkout that supplied meta.json. Skips publishing when
the tested commit is older than what is already published, when the status
branch probe fails open, or when the branch exists without readable meta.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

STATUS_BRANCH = "test-bisect-status"

# Matrix columns (left → right).
PLATFORM_COLUMNS = (
    ("android_native", "Android native"),
    ("expo_rn", "Expo/RN"),
    ("kmp", "KMP"),
    ("ios_native", "Native iOS"),
)

STATUS_CIRCLE = {
    "pass": "🟢",
    "fail": "🔴",
    "error": "🔴",
    "pending": "🟡",
    "skipped": "⚪",
}

SVG_FILL = {
    "pass": "#2da44e",
    "fail": "#cf222e",
    "error": "#cf222e",
    "pending": "#bf8700",
    "skipped": "#d0d7de",
}


def status_circle(status: str) -> str:
    return STATUS_CIRCLE.get(status, "⚪")


def _load_detail(path_env: str) -> dict:
    result_path = (os.environ.get(path_env) or "").strip()
    if not result_path:
        return {}
    path = Path(result_path)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {"error": f"invalid platform JSON: {exc}"}
    return data if isinstance(data, dict) else {}


def load_platform_status(
    *,
    path_env: str,
    paths_outcome_env: str,
    agent_outcome_env: str,
    verify_outcome_env: str,
    bisect_result_env: str,
    result_override_env: str,
    setup_label: str,
) -> tuple[str, dict]:
    """Return (status, detail) for one matrix column from verify JSON + step outcomes."""
    detail = _load_detail(path_env)
    paths_outcome = (os.environ.get(paths_outcome_env) or "").lower()
    agent_outcome = (os.environ.get(agent_outcome_env) or "").lower()
    verify_outcome = (os.environ.get(verify_outcome_env) or "").lower()
    bisect_result = (os.environ.get(bisect_result_env) or "").lower()

    forced = (os.environ.get(result_override_env) or "").strip()
    if forced == "skipped":
        return "skipped", detail

    if (
        not detail
        and not paths_outcome
        and not agent_outcome
        and not verify_outcome
        and not bisect_result
        and not forced
    ):
        return "skipped", detail

    if paths_outcome in ("", "skipped", "failure", "cancelled"):
        note = f"setup failed before the {setup_label} run"
        if bisect_result == "cancelled":
            note = f"bisect job was cancelled before the {setup_label} run"
        merged = {**detail, "argent_detail": detail.get("argent_detail") or note}
        return "error", merged

    if agent_outcome == "failure":
        return "fail", detail

    if isinstance(detail.get("status"), str) and detail["status"] in {"pass", "fail"}:
        return detail["status"], detail
    if verify_outcome == "success":
        return "pass", detail
    if verify_outcome == "failure":
        return "fail", detail
    if bisect_result == "failure":
        return "error", detail
    if verify_outcome in ("", "skipped") and agent_outcome in ("", "skipped"):
        return "error", detail
    return "fail", detail


def load_expo_rn_status() -> tuple[str, dict]:
    if (os.environ.get("TEST_BISECT_PLATFORM_JSON") or "").strip() and not (
        os.environ.get("TEST_BISECT_EXPO_RN_JSON") or ""
    ).strip():
        os.environ["TEST_BISECT_EXPO_RN_JSON"] = os.environ["TEST_BISECT_PLATFORM_JSON"]
    for src, dst in (
        ("PATHS_OUTCOME", "PATHS_OUTCOME_EXPO_RN"),
        ("AGENT_OUTCOME", "AGENT_OUTCOME_EXPO_RN"),
        ("VERIFY_OUTCOME", "VERIFY_OUTCOME_EXPO_RN"),
        ("BISECT_RESULT", "BISECT_RESULT_EXPO_RN"),
    ):
        if (os.environ.get(src) or "").strip() and not (os.environ.get(dst) or "").strip():
            os.environ[dst] = os.environ[src]

    return load_platform_status(
        path_env="TEST_BISECT_EXPO_RN_JSON",
        paths_outcome_env="PATHS_OUTCOME_EXPO_RN",
        agent_outcome_env="AGENT_OUTCOME_EXPO_RN",
        verify_outcome_env="VERIFY_OUTCOME_EXPO_RN",
        bisect_result_env="BISECT_RESULT_EXPO_RN",
        result_override_env="RESULT_EXPO_RN",
        setup_label="Expo/RN",
    )


def load_android_native_status() -> tuple[str, dict]:
    return load_platform_status(
        path_env="TEST_BISECT_ANDROID_NATIVE_JSON",
        paths_outcome_env="PATHS_OUTCOME_ANDROID_NATIVE",
        agent_outcome_env="AGENT_OUTCOME_ANDROID_NATIVE",
        verify_outcome_env="VERIFY_OUTCOME_ANDROID_NATIVE",
        bisect_result_env="BISECT_RESULT_ANDROID_NATIVE",
        result_override_env="RESULT_ANDROID_NATIVE",
        setup_label="Android native",
    )


def load_kmp_status() -> tuple[str, dict]:
    return load_platform_status(
        path_env="TEST_BISECT_KMP_JSON",
        paths_outcome_env="PATHS_OUTCOME_KMP",
        agent_outcome_env="AGENT_OUTCOME_KMP",
        verify_outcome_env="VERIFY_OUTCOME_KMP",
        bisect_result_env="BISECT_RESULT_KMP",
        result_override_env="RESULT_KMP",
        setup_label="KMP",
    )


def load_ios_native_status() -> tuple[str, dict]:
    return load_platform_status(
        path_env="TEST_BISECT_IOS_NATIVE_JSON",
        paths_outcome_env="PATHS_OUTCOME_IOS_NATIVE",
        agent_outcome_env="AGENT_OUTCOME_IOS_NATIVE",
        verify_outcome_env="VERIFY_OUTCOME_IOS_NATIVE",
        bisect_result_env="BISECT_RESULT_IOS_NATIVE",
        result_override_env="RESULT_IOS_NATIVE",
        setup_label="Native iOS",
    )


def build_status_matrix(
    *,
    android_native: str,
    expo_rn: str,
    kmp: str,
    ios_native: str,
) -> str:
    """One-line status: ``Android native 🟢 · Expo/RN 🔴 · KMP 🟢 · Native iOS 🟢``."""
    statuses = {
        "android_native": android_native,
        "expo_rn": expo_rn,
        "kmp": kmp,
        "ios_native": ios_native,
    }
    parts = [
        f"{label} {status_circle(statuses[app_id])}"
        for app_id, label in PLATFORM_COLUMNS
    ]
    return " · ".join(parts)


def build_status_svg(
    *,
    android_native: str,
    expo_rn: str,
    kmp: str,
    ios_native: str,
    run_url: str = "",
) -> str:
    """Inline SVG: ``Platform ● Platform ●`` for the skill-table status row."""
    statuses = {
        "android_native": android_native,
        "expo_rn": expo_rn,
        "kmp": kmp,
        "ios_native": ios_native,
    }
    font = (
        "-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"
    )
    # Approximate label widths at 12px (good enough for a fixed badge).
    char_w = 6.6
    pad_x = 6
    label_gap = 6  # space between label and circle
    group_gap = 14  # space between platform groups
    radius = 6
    height = 22
    baseline = 15
    cy = 11

    cursor = pad_x
    segments: list[tuple[str, str, float, float]] = []
    for app_id, label in PLATFORM_COLUMNS:
        fill = SVG_FILL.get(statuses[app_id], SVG_FILL["skipped"])
        text_w = max(len(label) * char_w, 1.0)
        circle_x = cursor + text_w + label_gap + radius
        # Anchor the label end so the gap to the circle is exactly label_gap.
        text_x = circle_x - label_gap - radius
        segments.append((label, fill, text_x, circle_x))
        cursor = circle_x + radius + group_gap
    width = int(cursor - group_gap + pad_x)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'role="img" aria-label="test-bisect status">',
        "<title>test-bisect status</title>",
    ]
    if run_url:
        parts.append(f'<a href="{_xml_escape(run_url)}">')
    for label, fill, text_x, circle_x in segments:
        parts.append(
            f'<text x="{text_x:.1f}" y="{baseline}" text-anchor="end" fill="#57606a" '
            f'font-size="12" font-family="{font}">{_xml_escape(label)}</text>'
        )
        parts.append(f'<circle cx="{circle_x:.1f}" cy="{cy}" r="{radius}" fill="{fill}"/>')
    if run_url:
        parts.append("</a>")
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def _xml_escape(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _git(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
    )


def is_ancestor(*, ancestor: str, descendant: str, repo: Path) -> bool | None:
    """True if ancestor is an ancestor of descendant. None if git cannot tell."""
    if not ancestor or not descendant:
        return None
    if ancestor == descendant:
        return True
    result = _git("merge-base", "--is-ancestor", ancestor, descendant, cwd=repo)
    if result.returncode == 0:
        return True
    if result.returncode == 1:
        return False
    print(
        f"warning: ancestry check failed for {ancestor[:12]}..{descendant[:12]}: "
        f"{result.stderr.strip() or result.stdout.strip()}",
        file=sys.stderr,
    )
    return None


def should_publish(
    *,
    tested_sha: str,
    run_id: int,
    run_attempt: int,
    published: dict | None,
    branch_state: str,
    repo: Path,
    phase: str = "",
) -> tuple[str, str]:
    """Return (decision, reason) where decision is publish | skip | error.

    Prefer newer tested commits over older reruns. Probe/config problems are
    ``error`` (fail the job). Freshness refusals for older runs are ``skip``
    (leave the job green).

    branch_state must come from the same remote probe/checkout used to publish:
    - absent: ls-remote confirmed the status branch does not exist (initial publish OK)
    - present: checkout exists; meta.json is required
    - unknown: probe failed; error rather than fail open as a first publish

    ``phase=pending`` publishes a yellow building badge at run start; a later
    final publish for the same (or newer) commit may overwrite it.
    """
    if not tested_sha:
        return "error", "tested head SHA is empty"

    state = (branch_state or "").strip().lower()
    phase_norm = (phase or "").strip().lower()
    if state == "unknown":
        return "error", (
            "could not confirm whether test-bisect-status exists; refusing publish"
        )
    if state == "absent":
        if published:
            return "error", "branch_state=absent but published meta was provided"
        return "publish", "status branch confirmed absent; initial publish"
    if state != "present":
        return "error", f"invalid STATUS_BRANCH_STATE {branch_state!r}; refusing publish"

    if not published:
        return "error", (
            "status branch exists but meta.json is missing/unreadable; refusing publish"
        )

    pub_sha = str(published.get("head_sha") or "").strip()
    pub_phase = str(published.get("phase") or "").strip().lower()
    try:
        pub_run = int(published.get("run_id") or 0)
        pub_attempt = int(published.get("run_attempt") or 0)
    except (TypeError, ValueError):
        pub_run, pub_attempt = 0, 0

    # Final results may always replace a pending badge for the same commit /
    # run, even when attempt numbers would otherwise look equal.
    if pub_phase == "pending" and phase_norm != "pending" and tested_sha == pub_sha:
        if (run_id, run_attempt) >= (pub_run, pub_attempt):
            return "publish", "replacing pending badge with final results"

    # Pending must not clobber a completed badge for an equal-or-older run
    # (e.g. retrying mark_running after report, or same attempt after finals).
    # A strictly newer run/attempt may show yellow again while rebuilding.
    if phase_norm == "pending" and pub_phase != "pending" and tested_sha == pub_sha:
        if (run_id, run_attempt) <= (pub_run, pub_attempt):
            return "skip", (
                f"refusing to overwrite final results for {tested_sha[:12]} "
                f"run {pub_run}.{pub_attempt} with pending {run_id}.{run_attempt}"
            )

    if tested_sha == pub_sha:
        if (run_id, run_attempt) >= (pub_run, pub_attempt):
            return "publish", "same commit; run/attempt is not older"
        return "skip", (
            f"same commit {tested_sha[:12]}; published run "
            f"{pub_run}.{pub_attempt} is newer than {run_id}.{run_attempt}"
        )

    tested_is_anc = is_ancestor(ancestor=tested_sha, descendant=pub_sha, repo=repo)
    if tested_is_anc is True:
        return "skip", (
            f"tested {tested_sha[:12]} is an ancestor of published {pub_sha[:12]}; "
            "refusing to overwrite newer results"
        )

    published_is_anc = is_ancestor(ancestor=pub_sha, descendant=tested_sha, repo=repo)
    if published_is_anc is True:
        return "publish", f"tested {tested_sha[:12]} descends from published {pub_sha[:12]}"

    # Diverged or unknown ancestry: fall back to run id ordering.
    if run_id > pub_run:
        return "publish", (
            f"run_id {run_id} is newer than published {pub_run} (ancestry unknown)"
        )
    if run_id < pub_run:
        return "skip", (
            f"run_id {run_id} is older than published {pub_run} (ancestry unknown)"
        )
    if run_attempt >= pub_attempt:
        return "publish", f"same run_id {run_id}; attempt {run_attempt} is not older"
    return "skip", f"same run_id {run_id}; published attempt {pub_attempt} is newer"


def load_published_meta(path: Path | None) -> dict | None:
    if path is None or not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"warning: ignoring invalid published meta {path}: {exc}", file=sys.stderr)
        return None
    return data if isinstance(data, dict) else None


def write_status_files(
    out_dir: Path,
    *,
    android_native: str,
    expo_rn: str,
    kmp: str,
    ios_native: str,
    run_url: str,
    head_sha: str,
    run_id: int,
    run_attempt: int,
    phase: str = "",
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    svg = build_status_svg(
        android_native=android_native,
        expo_rn=expo_rn,
        kmp=kmp,
        ios_native=ios_native,
        run_url=run_url,
    )
    (out_dir / "matrix.svg").write_text(svg, encoding="utf-8")
    (out_dir / "matrix.md").write_text(
        build_status_matrix(
            android_native=android_native,
            expo_rn=expo_rn,
            kmp=kmp,
            ios_native=ios_native,
        )
        + "\n",
        encoding="utf-8",
    )
    meta = {
        "head_sha": head_sha,
        "run_id": run_id,
        "run_attempt": run_attempt,
        "run_url": run_url,
        "statuses": {
            "android_native": android_native,
            "expo_rn": expo_rn,
            "kmp": kmp,
            "ios_native": ios_native,
        },
    }
    phase_norm = (phase or "").strip().lower()
    if phase_norm:
        meta["phase"] = phase_norm
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def _write_github_output(**kwargs: str) -> None:
    out = (os.environ.get("GITHUB_OUTPUT") or "").strip()
    if not out:
        return
    with Path(out).open("a", encoding="utf-8") as handle:
        for key, value in kwargs.items():
            handle.write(f"{key}={value}\n")


def main() -> int:
    phase = (os.environ.get("STATUS_PHASE") or "").strip().lower()
    if phase == "pending":
        expo_status, android_status, kmp_status, ios_native_status = (
            "pending",
            "pending",
            "pending",
            "pending",
        )
    else:
        expo_status, _ = load_expo_rn_status()
        android_status, _ = load_android_native_status()
        kmp_status, _ = load_kmp_status()
        ios_native_status, _ = load_ios_native_status()
    run_url = (os.environ.get("RUN_URL") or "").strip()
    head_sha = (os.environ.get("HEAD_SHA") or "").strip()
    repo = Path(os.environ.get("GITHUB_WORKSPACE") or ".").resolve()
    out_dir = Path(os.environ.get("STATUS_OUT_DIR") or (repo / "status-out")).resolve()
    published_meta_path_raw = (os.environ.get("PUBLISHED_META_PATH") or "").strip()
    published_meta_path = Path(published_meta_path_raw) if published_meta_path_raw else None
    branch_state = (os.environ.get("STATUS_BRANCH_STATE") or "").strip()

    try:
        run_id = int((os.environ.get("RUN_ID") or "0").strip() or "0")
        run_attempt = int((os.environ.get("RUN_ATTEMPT") or "0").strip() or "0")
    except ValueError:
        raise SystemExit("RUN_ID and RUN_ATTEMPT must be integers") from None

    published = load_published_meta(published_meta_path)
    decision, reason = should_publish(
        tested_sha=head_sha,
        run_id=run_id,
        run_attempt=run_attempt,
        published=published,
        branch_state=branch_state,
        repo=repo,
        phase=phase,
    )
    print(reason, file=sys.stderr)
    _write_github_output(
        should_publish="true" if decision == "publish" else "false",
        decision=decision,
        reason=reason,
    )

    # Always write outputs so the workflow can inspect them; push is gated separately.
    write_status_files(
        out_dir,
        android_native=android_status,
        expo_rn=expo_status,
        kmp=kmp_status,
        ios_native=ios_native_status,
        run_url=run_url,
        head_sha=head_sha,
        run_id=run_id,
        run_attempt=run_attempt,
        phase=phase,
    )
    print(
        build_status_matrix(
            android_native=android_status,
            expo_rn=expo_status,
            kmp=kmp_status,
            ios_native=ios_native_status,
        )
    )
    if decision == "error":
        print(f"Publish gate error for {STATUS_BRANCH}; failing job.", file=sys.stderr)
        return 1
    if decision == "skip":
        print(f"Skipping publish to {STATUS_BRANCH} (intentional).", file=sys.stderr)
        return 0
    print(f"Prepared status files in {out_dir}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
