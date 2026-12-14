#!/usr/bin/env python3
"""Select the attempt artifact that matches the latest started marker for a cell."""

from __future__ import annotations


def select_matching_started_attempt(
    *,
    started_attempts: dict[int, object],
    artifact_attempts: dict[int, object],
    markers_download_ok: bool,
) -> tuple[int | None, object | None, str | None]:
    """
    Return (attempt, artifact, error).

    - Marker download must succeed before any fallback is allowed.
    - When started markers exist, the artifact must match the latest started attempt
      (not merely the current workflow attempt).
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
