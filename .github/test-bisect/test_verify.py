#!/usr/bin/env python3
"""Regression tests for test-bisect verify.py Argent tree parsing."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

import verify


def _load_publish_status():
    path = Path(__file__).with_name("publish-status.py")
    spec = importlib.util.spec_from_file_location("publish_status", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


publish_status = _load_publish_status()


# Fixture Activity copy from fixtures/expo-app/src/app/index.tsx (ACTIVITY entries 3–4).
ACTIVITY_ARGENT_FLOW = "Tap shortcuts and Depth increment to exercise gestures."
ACTIVITY_DEPTH_CHECKS = "Use Depth increment when validating interaction flows."


def _mcp_event(
    call_id: str,
    tool_name: str,
    args: dict,
    *,
    result_text: str = "ok",
) -> dict:
    return {
        "type": "tool_call",
        "subtype": "completed",
        "call_id": call_id,
        "tool_call": {
            "mcpToolCall": {
                "args": {
                    "toolName": tool_name,
                    "providerIdentifier": "argent",
                    "args": args,
                },
                "result": {
                    "success": {
                        "content": [{"text": {"text": result_text}}],
                        "isError": False,
                    }
                },
            }
        },
    }


class ParseIncrementTargetsTests(unittest.TestCase):
    def test_legacy_frame_and_tap(self) -> None:
        blob = 'button "Depth increment" (0.10,0.40,0.30,0.08) tap=(0.25,0.44)'
        targets = verify.parse_increment_targets(blob)
        self.assertEqual(len(targets), 1)
        self.assertTrue(targets[0].contains(0.25, 0.44))

    def test_android_devtools_button_at_point(self) -> None:
        blob = 'Button "Depth increment" [clickable] @(0.5,0.825)'
        targets = verify.parse_increment_targets(blob)
        self.assertEqual(len(targets), 1)
        self.assertTrue(targets[0].contains(0.5, 0.825))

    def test_ios_accessibility_button_at_point(self) -> None:
        blob = 'AXButton "Depth increment" @(0.5,0.663)'
        targets = verify.parse_increment_targets(blob)
        self.assertEqual(len(targets), 1)
        self.assertTrue(targets[0].contains(0.5, 0.663))

    def test_compose_view_at_point(self) -> None:
        """Argent Compose trees emit View, not Button, for contentDescription."""
        blob = "\n".join(
            [
                'View "Depth increment / 0 / Depth value / Tap Depth to go deeper" '
                "[clickable] @(0.5,0.552)",
                '  View "Depth increment" @(0.5,0.552)',
                '  View "0" @(0.5,0.552)',
                '  View "Depth value" @(0.5,0.552)',
            ]
        )
        targets = verify.parse_increment_targets(blob)
        self.assertEqual(len(targets), 1)
        self.assertTrue(targets[0].contains(0.5, 0.552))
        self.assertTrue(targets[0].contains(0.5, 0.566))  # within POINT_EPS

    def test_compose_combined_parent_label_alone_is_not_a_target(self) -> None:
        blob = (
            'View "Depth increment / 0 / Depth value / Tap Depth to go deeper" '
            "[clickable] @(0.5,0.552)"
        )
        self.assertEqual(verify.parse_increment_targets(blob), [])

    def test_activity_prose_at_point_is_not_a_target(self) -> None:
        blob = "\n".join(
            [
                f'StaticText "{ACTIVITY_ARGENT_FLOW}" @(0.42,0.71)',
                f'StaticText "{ACTIVITY_DEPTH_CHECKS}" @(0.42,0.78)',
                'Button "Depth increment" [clickable] @(0.5,0.825)',
            ]
        )
        targets = verify.parse_increment_targets(blob)
        self.assertEqual(len(targets), 1)
        self.assertTrue(targets[0].contains(0.5, 0.825))
        self.assertFalse(targets[0].contains(0.42, 0.71))
        self.assertFalse(any(t.contains(0.42, 0.71) for t in targets))
        self.assertFalse(any(t.contains(0.42, 0.78) for t in targets))


class ActivityTextFalsePositiveTests(unittest.TestCase):
    """Tapping Activity text that mentions Depth increment must not verify as a pass."""

    def test_activity_tap_then_unchanged_depth_value_fails(self) -> None:
        tree = "\n".join(
            [
                'StaticText "Activity" @(0.5,0.65)',
                f'StaticText "{ACTIVITY_ARGENT_FLOW}" @(0.42,0.71)',
                f'StaticText "{ACTIVITY_DEPTH_CHECKS}" @(0.42,0.78)',
                'Button "Depth increment" [clickable] @(0.5,0.825)',
                'StaticText "Depth value" value="0" @(0.5,0.812)',
            ]
        )
        # Tap the Activity card text, then observe an unchanged Depth value.
        events = [
            {
                "type": "tool_call",
                "subtype": "completed",
                "call_id": "1",
                "tool_call": {
                    "mcpToolCall": {
                        "args": {
                            "toolName": "describe",
                            "providerIdentifier": "argent",
                            "args": {"udid": "emulator-5554"},
                        },
                        "result": {
                            "success": {
                                "content": [{"text": {"text": tree}}],
                                "isError": False,
                            }
                        },
                    }
                },
            },
            {
                "type": "tool_call",
                "subtype": "completed",
                "call_id": "2",
                "tool_call": {
                    "mcpToolCall": {
                        "args": {
                            "toolName": "gesture-tap",
                            "providerIdentifier": "argent",
                            "args": {"udid": "emulator-5554", "x": 0.42, "y": 0.71},
                        },
                        "result": {
                            "success": {
                                "content": [{"text": {"text": tree}}],
                                "isError": False,
                            }
                        },
                    }
                },
            },
            {
                "type": "tool_call",
                "subtype": "completed",
                "call_id": "3",
                "tool_call": {
                    "mcpToolCall": {
                        "args": {
                            "toolName": "describe",
                            "providerIdentifier": "argent",
                            "args": {"udid": "emulator-5554"},
                        },
                        "result": {
                            "success": {
                                "content": [
                                    {
                                        "text": {
                                            "text": tree
                                            + '\nStaticText "Depth value" value="0" @(0.5,0.812)'
                                        }
                                    }
                                ],
                                "isError": False,
                            }
                        },
                    }
                },
            },
        ]

        with tempfile.TemporaryDirectory() as tmp:
            trace = Path(tmp) / "trace.jsonl"
            trace.write_text(
                "\n".join(json.dumps(event) for event in events) + "\n",
                encoding="utf-8",
            )
            ok, detail = verify.parse_trace(trace)

        self.assertFalse(ok, detail)
        self.assertIn("no successful Argent execution of Depth increment", detail)
        self.assertIn(f"no successful Argent launch of {verify.APP_PACKAGE}", detail)


class DevBuildLaunchTests(unittest.TestCase):
    def test_launch_tap_and_observe_passes(self) -> None:
        tree = "\n".join(
            [
                'Button "Depth increment" [clickable] @(0.5,0.825)',
                'StaticText "Depth value" value="0" @(0.5,0.812)',
            ]
        )
        events = [
            _mcp_event(
                "0",
                "launch-app",
                {"udid": "emulator-5554", "bundleId": verify.APP_PACKAGE},
            ),
            _mcp_event("1", "describe", {"udid": "emulator-5554"}, result_text=tree),
            _mcp_event(
                "2",
                "gesture-tap",
                {"udid": "emulator-5554", "x": 0.5, "y": 0.825},
                result_text=tree,
            ),
            _mcp_event(
                "3",
                "describe",
                {"udid": "emulator-5554"},
                result_text=tree + '\nStaticText "Depth value" value="1" @(0.5,0.812)',
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            trace = Path(tmp) / "trace.jsonl"
            trace.write_text(
                "\n".join(json.dumps(event) for event in events) + "\n",
                encoding="utf-8",
            )
            ok, detail = verify.parse_trace(trace)
        self.assertTrue(ok, detail)
        self.assertIn(verify.APP_PACKAGE, detail)

    def test_compose_view_tap_and_observe_passes(self) -> None:
        tree = "\n".join(
            [
                'View "Depth increment / 0 / Depth value / Tap Depth to go deeper" '
                "[clickable] @(0.5,0.552)",
                '  View "Depth increment" @(0.5,0.552)',
                '  View "Depth value" @(0.5,0.552)',
            ]
        )
        after = tree.replace(" / 0 / ", " / 1 / ")
        events = [
            _mcp_event(
                "0",
                "launch-app",
                {"udid": "emulator-5554", "bundleId": verify.APP_PACKAGE},
            ),
            _mcp_event("1", "describe", {"udid": "emulator-5554"}, result_text=tree),
            _mcp_event(
                "2",
                "gesture-tap",
                {"udid": "emulator-5554", "x": 0.5, "y": 0.552},
                result_text=after,
            ),
            _mcp_event(
                "3",
                "describe",
                {"udid": "emulator-5554"},
                result_text=after,
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            trace = Path(tmp) / "trace.jsonl"
            trace.write_text(
                "\n".join(json.dumps(event) for event in events) + "\n",
                encoding="utf-8",
            )
            ok, detail = verify.parse_trace(trace)
        self.assertTrue(ok, detail)
        self.assertIn("Depth increment", detail)
        self.assertIn("Depth value", detail)

    def test_run_sequence_nested_selector_counts_as_increment(self) -> None:
        """Nested await-ui-element selector.text must count even alongside coordinate taps."""
        self.assertTrue(
            verify.params_target_increment(
                {
                    "udid": "emulator-5554",
                    "steps": [
                        {
                            "tool": "gesture-tap",
                            "args": {"udid": "emulator-5554", "x": 0.5, "y": 0.566},
                        },
                        {
                            "tool": "await-ui-element",
                            "args": {
                                "udid": "emulator-5554",
                                "condition": "visible",
                                "selector": {"text": "Depth increment"},
                            },
                        },
                    ],
                }
            )
        )

    def test_expo_go_launch_alone_fails(self) -> None:
        tree = 'Button "Depth increment" [clickable] @(0.5,0.825)\nStaticText "Depth value" value="0" @(0.5,0.812)'
        events = [
            _mcp_event(
                "0",
                "launch-app",
                {"udid": "emulator-5554", "bundleId": verify.EXPO_GO_PACKAGE},
            ),
            _mcp_event("1", "describe", {"udid": "emulator-5554"}, result_text=tree),
            _mcp_event(
                "2",
                "gesture-tap",
                {"udid": "emulator-5554", "x": 0.5, "y": 0.825},
                result_text=tree,
            ),
            _mcp_event("3", "describe", {"udid": "emulator-5554"}, result_text=tree),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            trace = Path(tmp) / "trace.jsonl"
            trace.write_text(
                "\n".join(json.dumps(event) for event in events) + "\n",
                encoding="utf-8",
            )
            ok, detail = verify.parse_trace(trace)
        self.assertFalse(ok, detail)
        self.assertIn(verify.EXPO_GO_PACKAGE, detail)
        self.assertIn(verify.APP_PACKAGE, detail)

    def test_argent_only_fails_without_expected_sha(self) -> None:
        """Bisect gate: Argent evidence only — no expected-SHA secret required."""
        tree = "\n".join(
            [
                'Button "Depth increment" [clickable] @(0.5,0.825)',
                'StaticText "Depth value" value="0" @(0.5,0.812)',
            ]
        )
        events = [
            _mcp_event(
                "0",
                "launch-app",
                {"udid": "emulator-5554", "bundleId": verify.APP_PACKAGE},
            ),
            _mcp_event("1", "describe", {"udid": "emulator-5554"}, result_text=tree),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            trace = root / "trace.jsonl"
            culprit = root / "culprit.txt"
            summary = root / "summary.md"
            platform_json = root / "platform.json"
            trace.write_text(
                "\n".join(json.dumps(event) for event in events) + "\n",
                encoding="utf-8",
            )
            culprit.write_text("a" * 40 + "\n", encoding="utf-8")
            os.environ["TEST_BISECT_TRACE"] = str(trace)
            os.environ["TEST_BISECT_CULPRIT_FILE"] = str(culprit)
            os.environ["TEST_BISECT_ARGENT_ONLY"] = "1"
            os.environ["GITHUB_STEP_SUMMARY"] = str(summary)
            os.environ["TEST_BISECT_PLATFORM_JSON"] = str(platform_json)
            os.environ.pop("TEST_BISECT_EXPECTED_SHA", None)
            try:
                self.assertEqual(verify.main(), 1)
            finally:
                os.environ.pop("TEST_BISECT_TRACE", None)
                os.environ.pop("TEST_BISECT_CULPRIT_FILE", None)
                os.environ.pop("TEST_BISECT_ARGENT_ONLY", None)
                os.environ.pop("GITHUB_STEP_SUMMARY", None)
                os.environ.pop("TEST_BISECT_PLATFORM_JSON", None)
            payload = json.loads(platform_json.read_text(encoding="utf-8"))
            self.assertFalse(payload["argent_ok"])
            self.assertFalse(payload["sha_ok"])


PUBLISH_TEST_SHA = "a" * 40


class PublishStatusMatrixTests(unittest.TestCase):
    def test_matrix_covers_both_fixtures_with_circles(self) -> None:
        labels = [label for _, label in publish_status.PLATFORM_COLUMNS]
        self.assertIn("Expo/RN", labels)
        self.assertIn("Android native", labels)
        self.assertIn("KMP", labels)
        self.assertIn("Native iOS", labels)
        matrix = publish_status.build_status_matrix(
            android_native="pass",
            expo_rn="fail",
            kmp="pass",
            ios_native="pass",
        )
        self.assertEqual(
            matrix,
            "Android native 🟢 · Expo/RN 🔴 · KMP 🟢 · Native iOS 🟢",
        )
        self.assertNotIn("Expo Go", matrix)
        self.assertNotIn("argent", matrix.lower())

    def test_skipped_uses_hollow_circle(self) -> None:
        matrix = publish_status.build_status_matrix(
            android_native="skipped",
            expo_rn="pass",
            kmp="skipped",
            ios_native="skipped",
        )
        self.assertEqual(
            matrix,
            "Android native ⚪ · Expo/RN 🟢 · KMP ⚪ · Native iOS ⚪",
        )

    def test_pending_uses_yellow_circle(self) -> None:
        matrix = publish_status.build_status_matrix(
            android_native="pending",
            expo_rn="pending",
            kmp="pending",
            ios_native="pending",
        )
        self.assertIn("🟡", matrix)
        self.assertIn("Android native", matrix)
        svg = publish_status.build_status_svg(
            android_native="pending",
            expo_rn="pending",
            kmp="pending",
            ios_native="pending",
        )
        self.assertIn("#bf8700", svg)
        self.assertIn("Android native", svg)
        self.assertIn("Expo/RN", svg)

    def test_svg_uses_fills_not_diagnostics(self) -> None:
        svg = publish_status.build_status_svg(
            android_native="pass",
            expo_rn="error",
            kmp="pass",
            ios_native="pass",
            run_url="https://example.test/run/1",
        )
        self.assertIn("#2da44e", svg)
        self.assertIn("#cf222e", svg)
        self.assertIn("https://example.test/run/1", svg)
        self.assertIn(">Android native</text>", svg)
        self.assertLess(svg.index("Android native"), svg.index("#2da44e"))
        self.assertNotIn("argent", svg.lower())

    def test_svg_label_circle_gap_is_consistent(self) -> None:
        svg = publish_status.build_status_svg(
            android_native="pass",
            expo_rn="fail",
            kmp="pass",
            ios_native="pass",
        )
        label_gap = 6.0
        radius = 6.0
        texts = re.findall(
            r'<text x="([0-9.]+)"[^>]*text-anchor="end"[^>]*>([^<]+)</text>',
            svg,
        )
        circles = re.findall(r'<circle cx="([0-9.]+)" cy="11" r="6"', svg)
        self.assertEqual(len(texts), 4)
        self.assertEqual(len(circles), 4)
        for (text_x, _label), circle_x in zip(texts, circles, strict=True):
            gap = float(circle_x) - radius - float(text_x)
            self.assertAlmostEqual(gap, label_gap, places=1)

    def test_final_results_replace_pending_badge(self) -> None:
        repo = Path(__file__).resolve().parents[2]
        sha = PUBLISH_TEST_SHA
        decision, reason = publish_status.should_publish(
            tested_sha=sha,
            run_id=10,
            run_attempt=1,
            published={
                "head_sha": sha,
                "run_id": 10,
                "run_attempt": 1,
                "phase": "pending",
            },
            branch_state="present",
            repo=repo,
            phase="",
        )
        self.assertEqual(decision, "publish", reason)
        self.assertIn("pending", reason)

    def test_pending_does_not_overwrite_final_same_run(self) -> None:
        repo = Path(__file__).resolve().parents[2]
        sha = PUBLISH_TEST_SHA
        decision, reason = publish_status.should_publish(
            tested_sha=sha,
            run_id=10,
            run_attempt=1,
            published={
                "head_sha": sha,
                "run_id": 10,
                "run_attempt": 1,
                "statuses": {"android_native": "pass", "expo_rn": "pass"},
            },
            branch_state="present",
            repo=repo,
            phase="pending",
        )
        self.assertEqual(decision, "skip", reason)
        self.assertIn("final results", reason)

    def test_newer_run_pending_may_overwrite_final(self) -> None:
        repo = Path(__file__).resolve().parents[2]
        sha = PUBLISH_TEST_SHA
        decision, reason = publish_status.should_publish(
            tested_sha=sha,
            run_id=11,
            run_attempt=1,
            published={
                "head_sha": sha,
                "run_id": 10,
                "run_attempt": 1,
            },
            branch_state="present",
            repo=repo,
            phase="pending",
        )
        self.assertEqual(decision, "publish", reason)

    def test_should_publish_rejects_older_ancestor(self) -> None:
        repo = Path(__file__).resolve().parents[2]
        older = (
            publish_status._git("rev-list", "--max-count=2", "HEAD", cwd=repo)
            .stdout.strip()
            .splitlines()
        )
        if len(older) < 2:
            self.skipTest("need at least two commits for ancestry test")
        newer_sha, older_sha = older[0], older[1]
        decision, reason = publish_status.should_publish(
            tested_sha=older_sha,
            run_id=99,
            run_attempt=1,
            published={"head_sha": newer_sha, "run_id": 1, "run_attempt": 1},
            branch_state="present",
            repo=repo,
        )
        self.assertEqual(decision, "skip")
        self.assertIn("ancestor", reason)

    def test_should_publish_allows_newer_descendant(self) -> None:
        repo = Path(__file__).resolve().parents[2]
        newer = (
            publish_status._git("rev-list", "--max-count=2", "HEAD", cwd=repo)
            .stdout.strip()
            .splitlines()
        )
        if len(newer) < 2:
            self.skipTest("need at least two commits for ancestry test")
        newer_sha, older_sha = newer[0], newer[1]
        decision, reason = publish_status.should_publish(
            tested_sha=newer_sha,
            run_id=1,
            run_attempt=1,
            published={"head_sha": older_sha, "run_id": 99, "run_attempt": 1},
            branch_state="present",
            repo=repo,
        )
        self.assertEqual(decision, "publish")
        self.assertIn("descends", reason)

    def test_should_publish_same_commit_requires_newer_run(self) -> None:
        repo = Path(__file__).resolve().parents[2]
        sha = PUBLISH_TEST_SHA
        decision, _ = publish_status.should_publish(
            tested_sha=sha,
            run_id=5,
            run_attempt=1,
            published={"head_sha": sha, "run_id": 6, "run_attempt": 1},
            branch_state="present",
            repo=repo,
        )
        self.assertEqual(decision, "skip")
        decision, _ = publish_status.should_publish(
            tested_sha=sha,
            run_id=6,
            run_attempt=2,
            published={"head_sha": sha, "run_id": 6, "run_attempt": 1},
            branch_state="present",
            repo=repo,
        )
        self.assertEqual(decision, "publish")

    def test_should_publish_unknown_branch_is_error(self) -> None:
        repo = Path(__file__).resolve().parents[2]
        sha = PUBLISH_TEST_SHA
        decision, reason = publish_status.should_publish(
            tested_sha=sha,
            run_id=99,
            run_attempt=1,
            published=None,
            branch_state="unknown",
            repo=repo,
        )
        self.assertEqual(decision, "error")
        self.assertIn("could not confirm", reason)

    def test_should_publish_absent_allows_initial(self) -> None:
        repo = Path(__file__).resolve().parents[2]
        sha = PUBLISH_TEST_SHA
        decision, reason = publish_status.should_publish(
            tested_sha=sha,
            run_id=1,
            run_attempt=1,
            published=None,
            branch_state="absent",
            repo=repo,
        )
        self.assertEqual(decision, "publish")
        self.assertIn("confirmed absent", reason)

    def test_should_publish_present_without_meta_is_error(self) -> None:
        repo = Path(__file__).resolve().parents[2]
        sha = PUBLISH_TEST_SHA
        decision, reason = publish_status.should_publish(
            tested_sha=sha,
            run_id=99,
            run_attempt=1,
            published=None,
            branch_state="present",
            repo=repo,
        )
        self.assertEqual(decision, "error")
        self.assertIn("meta.json", reason)


class AttemptArtifactTests(unittest.TestCase):
    def test_requires_latest_started_attempt(self) -> None:
        import attempt_artifacts

        attempt, path, error = attempt_artifacts.select_matching_started_attempt(
            started_attempts={1: "s1", 2: "s2"},
            artifact_attempts={1: "a1"},
            markers_download_ok=True,
        )
        self.assertEqual(attempt, 2)
        self.assertIsNone(path)
        self.assertIn("latest start was attempt 2", error or "")

    def test_marker_download_failure_blocks_fallback(self) -> None:
        import attempt_artifacts

        attempt, path, error = attempt_artifacts.select_matching_started_attempt(
            started_attempts={},
            artifact_attempts={1: "a1"},
            markers_download_ok=False,
        )
        self.assertIsNone(attempt)
        self.assertIsNone(path)
        self.assertIn("started-marker download did not succeed", error or "")

    def test_newest_report_for_same_agent_attempt_wins(self) -> None:
        import attempt_artifacts

        report_attempt, path, error = attempt_artifacts.select_newest_report_for_latest_agent(
            started_attempts={1: "s1"},
            reports_by_attempt={1: "fail-report", 2: "pass-report"},
            source_agent_by_report={1: 1, 2: 1},
            markers_download_ok=True,
            reports_download_ok=True,
        )
        self.assertIsNone(error)
        self.assertEqual(report_attempt, 2)
        self.assertEqual(path, "pass-report")

    def test_newer_report_missing_provenance_blocks_older_pass(self) -> None:
        import attempt_artifacts

        report_attempt, path, error = attempt_artifacts.select_newest_report_for_latest_agent(
            started_attempts={1: "s1"},
            reports_by_attempt={1: "pass-report", 2: "null-provenance-fail"},
            source_agent_by_report={1: 1},
            markers_download_ok=True,
            reports_download_ok=True,
        )
        self.assertEqual(report_attempt, 2)
        self.assertIsNone(path)
        self.assertIn("missing source_agent_attempt", error or "")
        self.assertIn("refusing to reuse an older pass", error or "")

    def test_report_download_failure_blocks_selection(self) -> None:
        import attempt_artifacts

        report_attempt, path, error = attempt_artifacts.select_newest_report_for_latest_agent(
            started_attempts={1: "s1"},
            reports_by_attempt={1: "pass-report"},
            source_agent_by_report={1: 1},
            markers_download_ok=True,
            reports_download_ok=False,
        )
        self.assertIsNone(report_attempt)
        self.assertIsNone(path)
        self.assertIn("report-artifact download did not succeed", error or "")


class LoadReportEnvTests(unittest.TestCase):
    def test_picks_latest_started_attempt_and_validates_outcomes(self) -> None:
        import load_report_env

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_id = "99"
            older = root / f"test-bisect-report-expo_rn-{run_id}-1"
            newer = root / f"test-bisect-report-expo_rn-{run_id}-2"
            older.mkdir()
            newer.mkdir()
            (root / f"test-bisect-started-expo_rn-{run_id}-1").mkdir()
            (root / f"test-bisect-started-expo_rn-{run_id}-2").mkdir()
            (older / "outcomes-expo_rn.json").write_text(
                json.dumps(
                    {
                        "paths_outcome": "success",
                        "agent_outcome": "failure",
                        "verify_outcome": "skipped",
                        "source_agent_attempt": 1,
                    }
                ),
                encoding="utf-8",
            )
            (newer / "outcomes-expo_rn.json").write_text(
                json.dumps(
                    {
                        "paths_outcome": "success",
                        "agent_outcome": "success",
                        "verify_outcome": "success",
                        "source_agent_attempt": 2,
                        "evil": "$(curl evil)",
                    }
                ),
                encoding="utf-8",
            )
            (newer / "test-bisect-expo-rn.json").write_text(
                json.dumps({"platform": "expo_rn", "status": "pass"}),
                encoding="utf-8",
            )
            # Poisoned outcome value must be dropped.
            android = root / f"test-bisect-report-android_native-{run_id}-1"
            android.mkdir()
            (root / f"test-bisect-started-android_native-{run_id}-1").mkdir()
            (android / "outcomes-android_native.json").write_text(
                json.dumps(
                    {
                        "paths_outcome": "success",
                        "agent_outcome": "rm -rf /",
                        "verify_outcome": "failure",
                        "source_agent_attempt": 1,
                    }
                ),
                encoding="utf-8",
            )
            kmp = root / f"test-bisect-report-kmp-{run_id}-1"
            kmp.mkdir()
            (root / f"test-bisect-started-kmp-{run_id}-1").mkdir()
            (kmp / "outcomes-kmp.json").write_text(
                json.dumps(
                    {
                        "paths_outcome": "success",
                        "agent_outcome": "success",
                        "verify_outcome": "success",
                        "source_agent_attempt": 1,
                    }
                ),
                encoding="utf-8",
            )
            (kmp / "test-bisect-kmp.json").write_text(
                json.dumps({"platform": "kmp", "status": "pass"}),
                encoding="utf-8",
            )
            ios_native = root / f"test-bisect-report-ios_native-{run_id}-1"
            ios_native.mkdir()
            (root / f"test-bisect-started-ios_native-{run_id}-1").mkdir()
            (ios_native / "outcomes-ios_native.json").write_text(
                json.dumps(
                    {
                        "paths_outcome": "success",
                        "agent_outcome": "success",
                        "verify_outcome": "success",
                        "source_agent_attempt": 1,
                    }
                ),
                encoding="utf-8",
            )
            (ios_native / "test-bisect-ios-native.json").write_text(
                json.dumps({"platform": "ios_native", "status": "pass"}),
                encoding="utf-8",
            )

            github_env = root / "github.env"
            os.environ["REPORT_ROOT"] = str(root)
            os.environ["GITHUB_RUN_ID"] = run_id
            os.environ["DOWNLOAD_STARTED_OUTCOME"] = "success"
            os.environ["DOWNLOAD_REPORT_OUTCOME"] = "success"
            os.environ["GITHUB_ENV"] = str(github_env)
            try:
                self.assertEqual(load_report_env.main(), 0)
            finally:
                os.environ.pop("REPORT_ROOT", None)
                os.environ.pop("GITHUB_RUN_ID", None)
                os.environ.pop("DOWNLOAD_STARTED_OUTCOME", None)
                os.environ.pop("DOWNLOAD_REPORT_OUTCOME", None)
                os.environ.pop("GITHUB_ENV", None)

            text = github_env.read_text(encoding="utf-8")
            self.assertIn("AGENT_OUTCOME_EXPO_RN=success", text)
            self.assertIn("VERIFY_OUTCOME_EXPO_RN=success", text)
            self.assertIn("AGENT_OUTCOME_ANDROID_NATIVE=", text)
            self.assertIn("VERIFY_OUTCOME_ANDROID_NATIVE=failure", text)
            self.assertIn("VERIFY_OUTCOME_KMP=success", text)
            self.assertIn("VERIFY_OUTCOME_IOS_NATIVE=success", text)
            selected = root / "selected" / "test-bisect-expo-rn.json"
            self.assertTrue(selected.is_file())
            kmp_selected = root / "selected" / "test-bisect-kmp.json"
            self.assertTrue(kmp_selected.is_file())
            self.assertEqual(
                json.loads(kmp_selected.read_text(encoding="utf-8"))["status"],
                "pass",
            )
            ios_native_selected = root / "selected" / "test-bisect-ios-native.json"
            self.assertTrue(ios_native_selected.is_file())
            self.assertEqual(
                json.loads(ios_native_selected.read_text(encoding="utf-8"))["status"],
                "pass",
            )

    def test_latest_started_without_report_refuses_stale_pass(self) -> None:
        import load_report_env

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_id = "42"
            # Prior attempt passed.
            old = root / f"test-bisect-report-android_native-{run_id}-1"
            old.mkdir()
            (root / f"test-bisect-started-android_native-{run_id}-1").mkdir()
            (old / "outcomes-android_native.json").write_text(
                json.dumps(
                    {
                        "paths_outcome": "success",
                        "agent_outcome": "success",
                        "verify_outcome": "success",
                        "source_agent_attempt": 1,
                    }
                ),
                encoding="utf-8",
            )
            (old / "test-bisect-android-native.json").write_text(
                json.dumps({"platform": "android_native", "status": "pass"}),
                encoding="utf-8",
            )
            # Later attempt started but never uploaded a report (verifier-only retry later).
            started = root / f"test-bisect-started-android_native-{run_id}-2"
            started.mkdir()
            (started / "started.json").write_text('{"started":true}\n', encoding="utf-8")

            github_env = root / "github.env"
            os.environ["REPORT_ROOT"] = str(root)
            os.environ["GITHUB_RUN_ID"] = run_id
            os.environ["DOWNLOAD_STARTED_OUTCOME"] = "success"
            os.environ["DOWNLOAD_REPORT_OUTCOME"] = "success"
            os.environ["GITHUB_ENV"] = str(github_env)
            try:
                self.assertEqual(load_report_env.main(), 1)
            finally:
                os.environ.pop("REPORT_ROOT", None)
                os.environ.pop("GITHUB_RUN_ID", None)
                os.environ.pop("DOWNLOAD_STARTED_OUTCOME", None)
                os.environ.pop("DOWNLOAD_REPORT_OUTCOME", None)
                os.environ.pop("GITHUB_ENV", None)

            text = github_env.read_text(encoding="utf-8")
            self.assertIn("PATHS_OUTCOME_ANDROID_NATIVE=failure", text)
            self.assertIn("VERIFY_OUTCOME_ANDROID_NATIVE=failure", text)
            selected = json.loads(
                (root / "selected" / "test-bisect-android-native.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(selected["status"], "fail")
            self.assertIn("latest agent attempt is 2", selected["argent_detail"])

    def test_verifier_retry_picks_newest_report_for_same_agent(self) -> None:
        import load_report_env

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_id = "55"
            fail_report = root / f"test-bisect-report-android_native-{run_id}-1"
            pass_report = root / f"test-bisect-report-android_native-{run_id}-2"
            fail_report.mkdir()
            pass_report.mkdir()
            (root / f"test-bisect-started-android_native-{run_id}-1").mkdir()
            (fail_report / "outcomes-android_native.json").write_text(
                json.dumps(
                    {
                        "paths_outcome": "success",
                        "agent_outcome": "success",
                        "verify_outcome": "failure",
                        "source_agent_attempt": 1,
                    }
                ),
                encoding="utf-8",
            )
            (fail_report / "test-bisect-android-native.json").write_text(
                json.dumps({"platform": "android_native", "status": "fail"}),
                encoding="utf-8",
            )
            (pass_report / "outcomes-android_native.json").write_text(
                json.dumps(
                    {
                        "paths_outcome": "success",
                        "agent_outcome": "success",
                        "verify_outcome": "success",
                        "source_agent_attempt": 1,
                    }
                ),
                encoding="utf-8",
            )
            (pass_report / "test-bisect-android-native.json").write_text(
                json.dumps({"platform": "android_native", "status": "pass"}),
                encoding="utf-8",
            )
            github_env = root / "github.env"
            os.environ["REPORT_ROOT"] = str(root)
            os.environ["GITHUB_RUN_ID"] = run_id
            os.environ["DOWNLOAD_STARTED_OUTCOME"] = "success"
            os.environ["DOWNLOAD_REPORT_OUTCOME"] = "success"
            os.environ["GITHUB_ENV"] = str(github_env)
            try:
                self.assertEqual(load_report_env.main(), 1)  # other cells missing → selection error
            finally:
                os.environ.pop("REPORT_ROOT", None)
                os.environ.pop("GITHUB_RUN_ID", None)
                os.environ.pop("DOWNLOAD_STARTED_OUTCOME", None)
                os.environ.pop("DOWNLOAD_REPORT_OUTCOME", None)
                os.environ.pop("GITHUB_ENV", None)
            text = github_env.read_text(encoding="utf-8")
            self.assertIn("VERIFY_OUTCOME_ANDROID_NATIVE=success", text)
            selected = json.loads(
                (root / "selected" / "test-bisect-android-native.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(selected["status"], "pass")

    def test_failed_marker_download_refuses_fallback(self) -> None:
        import load_report_env

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_id = "7"
            report = root / f"test-bisect-report-expo_rn-{run_id}-1"
            report.mkdir()
            (report / "outcomes-expo_rn.json").write_text(
                json.dumps(
                    {
                        "paths_outcome": "success",
                        "agent_outcome": "success",
                        "verify_outcome": "success",
                        "source_agent_attempt": 1,
                    }
                ),
                encoding="utf-8",
            )
            github_env = root / "github.env"
            os.environ["REPORT_ROOT"] = str(root)
            os.environ["GITHUB_RUN_ID"] = run_id
            os.environ["DOWNLOAD_STARTED_OUTCOME"] = "failure"
            os.environ["DOWNLOAD_REPORT_OUTCOME"] = "success"
            os.environ["GITHUB_ENV"] = str(github_env)
            try:
                self.assertEqual(load_report_env.main(), 1)
            finally:
                os.environ.pop("REPORT_ROOT", None)
                os.environ.pop("GITHUB_RUN_ID", None)
                os.environ.pop("DOWNLOAD_STARTED_OUTCOME", None)
                os.environ.pop("DOWNLOAD_REPORT_OUTCOME", None)
                os.environ.pop("GITHUB_ENV", None)
            text = github_env.read_text(encoding="utf-8")
            self.assertIn("VERIFY_OUTCOME_EXPO_RN=failure", text)
            selected = json.loads(
                (root / "selected" / "test-bisect-expo-rn.json").read_text(encoding="utf-8")
            )
            self.assertIn("started-marker download did not succeed", selected["argent_detail"])

    def test_load_report_env_refuses_partial_report_download(self) -> None:
        import load_report_env

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_id = "8"
            report = root / f"test-bisect-report-expo_rn-{run_id}-1"
            report.mkdir()
            (report / "outcomes-expo_rn.json").write_text(
                json.dumps(
                    {
                        "paths_outcome": "success",
                        "agent_outcome": "success",
                        "verify_outcome": "success",
                        "source_agent_attempt": 1,
                    }
                ),
                encoding="utf-8",
            )
            github_env = root / "github.env"
            os.environ["REPORT_ROOT"] = str(root)
            os.environ["GITHUB_RUN_ID"] = run_id
            os.environ["DOWNLOAD_STARTED_OUTCOME"] = "success"
            os.environ["DOWNLOAD_REPORT_OUTCOME"] = "failure"
            os.environ["GITHUB_ENV"] = str(github_env)
            try:
                self.assertEqual(load_report_env.main(), 1)
            finally:
                os.environ.pop("REPORT_ROOT", None)
                os.environ.pop("GITHUB_RUN_ID", None)
                os.environ.pop("DOWNLOAD_STARTED_OUTCOME", None)
                os.environ.pop("DOWNLOAD_REPORT_OUTCOME", None)
                os.environ.pop("GITHUB_ENV", None)
            text = github_env.read_text(encoding="utf-8")
            self.assertIn("VERIFY_OUTCOME_EXPO_RN=failure", text)
            selected = json.loads(
                (root / "selected" / "test-bisect-expo-rn.json").read_text(encoding="utf-8")
            )
            self.assertIn("report-artifact download did not succeed", selected["argent_detail"])


class VerifySummaryLabelTests(unittest.TestCase):
    def test_android_native_summary_label(self) -> None:
        self.assertEqual(
            verify.platform_summary_label("android_native"),
            "Android native on Android",
        )
        self.assertEqual(
            verify.platform_summary_label("expo_rn"),
            "Expo Development Build on Android",
        )
        self.assertEqual(
            verify.platform_summary_label("kmp"),
            "KMP on Android",
        )
        self.assertEqual(
            verify.platform_summary_label("ios_native"),
            "Native iOS on iOS",
        )

    def test_write_summary_uses_platform(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "summary.md"
            verify.write_summary(
                path,
                platform="android_native",
                argent_ok=True,
                argent_detail="ok",
                reported="a" * 40,
                overall_ok=True,
            )
            text = path.read_text(encoding="utf-8")
            self.assertIn("Platform: Android native on Android", text)
            self.assertNotIn("Expo Development Build on Android", text)


class VerifyPackageEnvTests(unittest.TestCase):
    def test_app_package_defaults_to_expo(self) -> None:
        os.environ.pop("TEST_BISECT_APP_PACKAGE", None)
        self.assertEqual(verify.app_package(), "com.ariadne.expoapp")

    def test_app_package_respects_env(self) -> None:
        os.environ["TEST_BISECT_APP_PACKAGE"] = "com.ariadne.androidnative"
        try:
            self.assertEqual(verify.app_package(), "com.ariadne.androidnative")
        finally:
            os.environ.pop("TEST_BISECT_APP_PACKAGE", None)

    def test_platform_id_respects_env(self) -> None:
        os.environ["TEST_BISECT_PLATFORM"] = "android_native"
        try:
            self.assertEqual(verify.platform_id(), "android_native")
        finally:
            os.environ.pop("TEST_BISECT_PLATFORM", None)


if __name__ == "__main__":
    unittest.main()
