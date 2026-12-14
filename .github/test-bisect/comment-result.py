#!/usr/bin/env python3
"""Post or update a PR comment with the test-bisect platform result matrix."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

MARKER = "<!-- test-bisect-result -->"
DEFAULT_BOT_AUTHOR = "github-actions[bot]"

# Matrix columns (left → right). Values are cell labels for this run.
PLATFORM_COLUMNS = (
    ("android_native", "Android native"),
    ("expo_rn", "Expo Development Build"),
)


def cell_label(status: str) -> str:
    mapping = {
        "pass": "✅ pass",
        "fail": "❌ fail",
        "error": "⚠️ error",
        "skipped": "—",
    }
    return mapping.get(status, status or "—")


def experiment_score(statuses: list[str]) -> tuple[int, int]:
    """Count passed / run. Skipped cells are omitted from the total."""
    run = [status for status in statuses if status and status != "skipped"]
    passed = sum(1 for status in run if status == "pass")
    return passed, len(run)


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

    # No artifact and no per-cell outcomes → skipped (cell did not run).
    if (
        not detail
        and not paths_outcome
        and not agent_outcome
        and not verify_outcome
        and not bisect_result
        and not forced
    ):
        return "skipped", detail

    # Setup never reached a successful Prepare agent paths step.
    if paths_outcome in ("", "skipped", "failure", "cancelled"):
        note = f"setup failed before the {setup_label} run"
        if bisect_result == "cancelled":
            note = f"bisect job was cancelled before the {setup_label} run"
        merged = {**detail, "argent_detail": detail.get("argent_detail") or note}
        return "error", merged

    # A failing agent must not be reported as pass even if verify JSON looks green.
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
    """Compatibility wrapper used by unit tests / legacy single-job env names."""
    # Map legacy single-job env names when per-cell names are unset.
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
        setup_label="Expo Development Build",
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


def _append_platform_diagnostics(lines: list[str], *, label: str, status: str, detail: dict) -> None:
    """Append per-fixture diagnostics so one cell cannot hide another."""
    if status == "skipped" and not detail:
        return
    lines.append(f"### {label}")
    lines.append("")
    lines.append(f"Status: {cell_label(status)}")
    reported = detail.get("reported")
    if isinstance(reported, str) and reported:
        lines.append(f"Reported culprit: `{reported}`")
    argent_detail = detail.get("argent_detail")
    if isinstance(argent_detail, str) and argent_detail:
        lines.append(f"Argent: {argent_detail}")
    error = detail.get("error")
    if isinstance(error, str) and error:
        lines.append(f"Note: {error}")
    lines.append("")


def build_body(
    *,
    android_native: str,
    expo_rn: str,
    android_detail: dict | None = None,
    expo_detail: dict | None = None,
    detail: dict | None = None,
) -> str:
    # `detail` kept for older unit tests; prefer per-platform detail dicts.
    android_detail = android_detail if isinstance(android_detail, dict) else {}
    expo_detail = expo_detail if isinstance(expo_detail, dict) else {}
    if detail and not android_detail and not expo_detail:
        # Legacy single-detail callers (Expo-only era).
        expo_detail = detail

    run_url = (os.environ.get("RUN_URL") or "").strip()
    head_sha = (os.environ.get("HEAD_SHA") or "").strip()
    headers = [label for _, label in PLATFORM_COLUMNS]
    statuses = [android_native, expo_rn]
    cells = [cell_label(status) for status in statuses]
    passed, total = experiment_score(statuses)
    if total == 0:
        summary = "Passed **0** of **0** experiments (none run)."
    else:
        summary = f"Passed **{passed}** of **{total}** experiments."

    lines = [
        MARKER,
        "## test-bisect",
        "",
        "CI check for the **`search-first-bad-commit`** skill: find the first bad "
        "commit for a UI regression by rebuilding older revisions and replaying an "
        "Argent repro on device.",
        "",
        "Fixtures: **Android native** and **Expo Development Build** on Android — tap "
        "`Depth increment` and check that `Depth value` increases (**GOOD**) vs stays "
        "the same (**BAD**).",
        "",
        summary,
        "",
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
        "| " + " | ".join(cells) + " |",
        "",
    ]
    if head_sha:
        lines.append(f"PR head: `{head_sha}`")
        lines.append("")
    _append_platform_diagnostics(
        lines,
        label="Android native",
        status=android_native,
        detail=android_detail,
    )
    _append_platform_diagnostics(
        lines,
        label="Expo Development Build",
        status=expo_rn,
        detail=expo_detail,
    )
    if run_url:
        lines.append(f"[Workflow run]({run_url})")
    lines.append("")
    return "\n".join(lines)


def api_request(method: str, url: str, token: str, payload: dict | None = None) -> object:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "test-bisect-comment-result",
            **({"Content-Type": "application/json"} if payload is not None else {}),
        },
    )
    try:
        with urllib.request.urlopen(request) as response:
            body = response.read().decode("utf-8")
            return json.loads(body) if body else None
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API {method} {url} failed ({exc.code}): {err_body}") from exc


def expected_comment_authors() -> set[str]:
    # Only the Actions bot (plus an explicit override). Never trust GITHUB_ACTOR —
    # that is the user who triggered @test-bisect and must not own the result comment.
    authors = {DEFAULT_BOT_AUTHOR}
    override = (os.environ.get("EXPECTED_COMMENT_AUTHOR") or "").strip()
    if override:
        authors.add(override)
    return authors


def is_bot_result_comment(comment: dict, authors: set[str]) -> bool:
    user = comment.get("user")
    login = ""
    if isinstance(user, dict):
        login = str(user.get("login") or "")
    if login not in authors:
        return False
    body = comment.get("body") or ""
    return body.lstrip().startswith(MARKER)


def find_existing_comment(repo: str, issue_number: str, token: str) -> int | None:
    authors = expected_comment_authors()
    # Paginate lightly; result comments stay near the end on active PRs.
    page = 1
    while page <= 10:
        url = (
            f"https://api.github.com/repos/{repo}/issues/{issue_number}/comments"
            f"?per_page=100&page={page}"
        )
        comments = api_request("GET", url, token)
        if not isinstance(comments, list) or not comments:
            return None
        for comment in comments:
            if not isinstance(comment, dict):
                continue
            if not is_bot_result_comment(comment, authors):
                continue
            comment_id = comment.get("id")
            if isinstance(comment_id, int):
                return comment_id
        if len(comments) < 100:
            return None
        page += 1
    return None


def post_or_update(body: str) -> None:
    token = (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()
    repo = (os.environ.get("GITHUB_REPOSITORY") or "").strip()
    issue_number = (os.environ.get("PR_NUMBER") or "").strip()
    if not token or not repo or not issue_number:
        raise SystemExit("GITHUB_TOKEN, GITHUB_REPOSITORY, and PR_NUMBER are required")

    existing = find_existing_comment(repo, issue_number, token)
    if existing is not None:
        url = f"https://api.github.com/repos/{repo}/issues/comments/{existing}"
        api_request("PATCH", url, token, {"body": body})
        print(f"Updated existing test-bisect comment {existing}")
        return

    url = f"https://api.github.com/repos/{repo}/issues/{issue_number}/comments"
    created = api_request("POST", url, token, {"body": body})
    comment_id = created.get("id") if isinstance(created, dict) else None
    print(f"Created test-bisect comment {comment_id}")


def main() -> int:
    expo_status, expo_detail = load_expo_rn_status()
    android_status, android_detail = load_android_native_status()
    body = build_body(
        android_native=android_status,
        expo_rn=expo_status,
        android_detail=android_detail if isinstance(android_detail, dict) else {},
        expo_detail=expo_detail if isinstance(expo_detail, dict) else {},
    )
    print(body)
    try:
        post_or_update(body)
    except Exception as exc:  # noqa: BLE001 - reporting must not fail the workflow red/green signal
        print(f"warning: could not post PR comment: {exc}", file=sys.stderr)
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
