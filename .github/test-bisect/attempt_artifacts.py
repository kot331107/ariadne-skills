#!/usr/bin/env python3
"""Select attempt artifacts using started markers and source-agent provenance."""

from __future__ import annotations


def select_matching_started_attempt(
    *,
    started_attempts: dict[int, object],
    artifact_attempts: dict[int, object],
    markers_download_ok: bool,
) -> tuple[int | None, object | None, str | None]:
    """
    Return (attempt, artifact, error) for agent artifacts.

    - Marker download must succeed before any fallback is allowed.
    - When started markers exist, the artifact must match the latest started attempt.
    - When marker download succeeded and no starts are recorded, fall back to the
      latest artifact (cell was not re-driven).
    """
    if not markers_download_ok:
        return None, None, (
            "started-marker download did not succeed; refusing to fall back to an older artifact"
        )

    if started_attempts:
        latest_started = max(started_attempts)
        artifact = artifact_attempts.get(latest_started)
        if artifact is None:
            return latest_started, None, (
                f"latest start was attempt {latest_started} but no matching artifact was uploaded; "
                "refusing to reuse an older pass"
            )
        return latest_started, artifact, None

    if artifact_attempts:
        latest = max(artifact_attempts)
        return latest, artifact_attempts[latest], None

    return None, None, "no started marker and no artifact available"


def select_newest_report_for_latest_agent(
    *,
    started_attempts: dict[int, object],
    reports_by_attempt: dict[int, object],
    source_agent_by_report: dict[int, int],
    markers_download_ok: bool,
    reports_download_ok: bool,
) -> tuple[int | None, object | None, str | None]:
    """
    Return (report_attempt, report, error).

    Prefer the newest verification report whose ``source_agent_attempt`` matches the
    latest agent start. That way a verifier-only retry (new report, same agent) wins
    over the older failing report for the same agent attempt.

    Both marker and report artifact downloads must succeed before any result is trusted;
    a partial report download can otherwise hide a newer failure and revive an older pass.
    """
    if not markers_download_ok:
        return None, None, (
            "started-marker download did not succeed; refusing to fall back to an older artifact"
        )
    if not reports_download_ok:
        return None, None, (
            "report-artifact download did not succeed; refusing to select from a partial download"
        )

    if not reports_by_attempt:
        return None, None, "no started marker and no report available"

    # A newer report with null/missing provenance (e.g. verify failed before select)
    # must block reuse of an older pass.
    newest_report = max(reports_by_attempt)
    if newest_report not in source_agent_by_report:
        return newest_report, None, (
            f"report attempt {newest_report} is missing source_agent_attempt; "
            "refusing to reuse an older pass"
        )

    if started_attempts:
        latest_agent = max(started_attempts)
    elif source_agent_by_report:
        latest_agent = max(source_agent_by_report.values())
    else:
        return newest_report, reports_by_attempt[newest_report], None

    candidates = {
        report_attempt: reports_by_attempt[report_attempt]
        for report_attempt, source in source_agent_by_report.items()
        if source == latest_agent and report_attempt in reports_by_attempt
    }
    if not candidates:
        return latest_agent, None, (
            f"latest agent attempt is {latest_agent} but no verification report records "
            f"source_agent_attempt={latest_agent}; refusing to reuse an older report"
        )

    report_attempt = max(candidates)
    # If anything newer than the chosen candidate lacks usable provenance mapping,
    # we already errored above when newest_report was missing. If newest has
    # provenance for a different agent, still refuse an older pass for latest_agent.
    if newest_report not in candidates:
        return newest_report, None, (
            f"newest report attempt {newest_report} does not verify latest agent "
            f"attempt {latest_agent}; refusing to reuse an older pass"
        )

    return report_attempt, candidates[report_attempt], None
