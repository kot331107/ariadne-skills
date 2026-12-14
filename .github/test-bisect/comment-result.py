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


def _load_detail() -> dict:
    result_path = (os.environ.get("TEST_BISECT_PLATFORM_JSON") or "").strip()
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


def load_expo_rn_status() -> tuple[str, dict]:
    """Return (status, detail) for the Expo Development Build column from verify JSON + step outcomes."""
    detail = _load_detail()
    paths_outcome = (os.environ.get("PATHS_OUTCOME") or "").lower()
    agent_outcome = (os.environ.get("AGENT_OUTCOME") or "").lower()
    verify_outcome = (os.environ.get("VERIFY_OUTCOME") or "").lower()
    bisect_result = (os.environ.get("BISECT_RESULT") or "").lower()

    # Setup never reached a successful Prepare agent paths step.
    if paths_outcome in ("", "skipped", "failure", "cancelled"):
        note = "setup failed before the Expo Development Build run"
        if bisect_result == "cancelled":
            note = "bisect job was cancelled before the Expo Development Build run"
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


def build_body(*, android_native: str, expo_rn: str, detail: dict) -> str:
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
        "Current fixture: **Expo Development Build** on Android — tap `Depth increment` "
        "and check that `Depth value` increases (**GOOD**) vs stays the same (**BAD**).",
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
    reported = detail.get("reported")
    if isinstance(reported, str) and reported:
        lines.append(f"Reported culprit: `{reported}`")
    argent_detail = detail.get("argent_detail")
    if isinstance(argent_detail, str) and argent_detail:
        lines.append(f"Argent: {argent_detail}")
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
    expo_status, detail = load_expo_rn_status()
    android_status = (os.environ.get("RESULT_ANDROID_NATIVE") or "skipped").strip() or "skipped"
    body = build_body(
        android_native=android_status,
        expo_rn=expo_status,
        detail=detail if isinstance(detail, dict) else {},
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
