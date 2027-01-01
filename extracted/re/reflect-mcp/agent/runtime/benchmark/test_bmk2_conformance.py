# @scry.bind impl.bmk2-ct~00000000 spec.benchmark-lifecycle-attribution~d4336e92
"""S-BMK2 conformance tests.

Covers all CT-BMK2-* test cases from
spec.benchmark-lifecycle-attribution~d4336e92.

Run:
    uv run python -m unittest \
        agent.runtime.benchmark.test_bmk2_conformance

All 39 CT-BMK1-* tests also run from test_bmk1_conformance.py.
Run the full suite:
    uv run python -m unittest \
        agent.runtime.benchmark.test_bmk1_conformance \
        agent.runtime.benchmark.test_bmk2_conformance

Conformance tests:
  CT-BMK2-OPEN-AUTHORITY          FR1 control layer rejected
  CT-BMK2-VERIFIED-DONE-CLOSE     FR3 owning-track close
  CT-BMK2-REOPEN-FROM-OPEN        FR9 correction on in-progress
  CT-BMK2-REWORK-FROM-CLOSED      FR9 correction on accepted
  CT-BMK2-ACTIVE-TASK-ATTRIBUTION FR6 task attribution
  CT-BMK2-AMBIENT-ATTRIBUTION     FR6 ambient fallback
  CT-BMK2-INBOX-LINKAGE-RECORDED  FR7 inbox_messages recorded
  CT-BMK2-WAIT-TIME               FR8 wait_time computation
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.runtime.benchmark.bmk1_schema import ConformanceError
from agent.runtime.benchmark.bmk2_lifecycle import (
    ROLE_CONTROL_LAYER,
    ROLE_PLANNING_PASS,
    STATUS_ACCEPTED,
    STATUS_IN_PROGRESS,
    advance_deliverable_to_in_progress,
    apply_correction,
    attribute_wake_cost,
    close_deliverable,
    compute_correction_count,
    compute_time_to_done,
    compute_wait_time,
    open_deliverable,
    record_inbox_linkage,
)


# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------


def _base_extras(owning_track: str = "reflect-worker") -> dict:
    """Minimal deliverable extras conforming to S-BMK1 FR1."""
    return {
        "estimate_cost_usd": 0.5,
        "estimate_turns": 20,
        "estimate_wall_clock_min": 20,
        "estimate_declared_at": "2026-12-12T21:17:14Z",
        "estimate_expected_start": "2026-12-12T21:17:14Z",
        "estimate_eta": "2026-12-12T22:00:00Z",
        "estimate_model": "claude-sonnet-4-6",
        "estimate_reflect_version": "v0.9.29",
        "planning_cost_usd": 0.0,
        "category": "spec-writing",
        "owning_track": owning_track,
        "verified_done": False,
        "reopen_count": 0,
        "rework_count": 0,
        "benchmark_id": None,
        "benchmark_run_id": None,
    }


# ------------------------------------------------------------------
# CT-BMK2-OPEN-AUTHORITY
# ------------------------------------------------------------------


class CTBmk2OpenAuthority(unittest.TestCase):
    """FR1 / INV-BMK2-OPEN-AUTHORITY — control layer rejected."""

    def test_planning_pass_may_open(self):
        """Planning pass is permitted to open a deliverable."""
        extras = _base_extras()
        result = open_deliverable(ROLE_PLANNING_PASS, extras)
        self.assertEqual(result["lifecycle_status"], "declared")

    def test_control_layer_rejected(self):
        """Control layer is forbidden from opening a deliverable."""
        extras = _base_extras()
        with self.assertRaises(ConformanceError) as ctx:
            open_deliverable(ROLE_CONTROL_LAYER, extras)
        self.assertIn("INV-BMK2-OPEN-AUTHORITY", str(ctx.exception))

    def test_arbitrary_caller_allowed(self):
        """Non-control-layer callers (e.g. track names) are permitted."""
        extras = _base_extras()
        result = open_deliverable("architect", extras)
        self.assertEqual(result["lifecycle_status"], "declared")

    def test_open_does_not_modify_original(self):
        """open_deliverable returns a new dict; original is unmodified."""
        extras = _base_extras()
        result = open_deliverable(ROLE_PLANNING_PASS, extras)
        self.assertIsNot(result, extras)
        self.assertNotIn("lifecycle_status", extras)


# ------------------------------------------------------------------
# CT-BMK2-VERIFIED-DONE-CLOSE
# ------------------------------------------------------------------


class CTBmk2VerifiedDoneClose(unittest.TestCase):
    """FR3 / INV-BMK2-CLOSE-TRIGGER — owning track closes deliverable."""

    def _in_progress_extras(self) -> dict:
        extras = open_deliverable(ROLE_PLANNING_PASS, _base_extras())
        return advance_deliverable_to_in_progress(extras)

    def test_owning_track_can_close(self):
        """Owning track writes verified_done=True; state → accepted."""
        extras = self._in_progress_extras()
        result = close_deliverable(
            caller_track="reflect-worker",
            extras=extras,
            closed_at="2026-12-12T22:00:00Z",
        )
        self.assertTrue(result["verified_done"])
        self.assertEqual(result["closed_at"], "2026-12-12T22:00:00Z")
        self.assertEqual(result["lifecycle_status"], STATUS_ACCEPTED)

    def test_non_owning_track_rejected(self):
        """A different track cannot close the deliverable."""
        extras = self._in_progress_extras()
        with self.assertRaises(ConformanceError) as ctx:
            close_deliverable(
                caller_track="architect",
                extras=extras,
                closed_at="2026-12-12T22:00:00Z",
            )
        self.assertIn("INV-BMK2-CLOSE-TRIGGER", str(ctx.exception))

    def test_closed_at_set_automatically_when_absent(self):
        """closed_at defaults to now when not provided."""
        extras = self._in_progress_extras()
        result = close_deliverable(
            caller_track="reflect-worker",
            extras=extras,
        )
        self.assertIsNotNone(result.get("closed_at"))

    def test_cannot_close_declared_deliverable(self):
        """A declared deliverable must be advanced to in-progress first."""
        extras = open_deliverable(ROLE_PLANNING_PASS, _base_extras())
        with self.assertRaises(ConformanceError):
            close_deliverable(caller_track="reflect-worker", extras=extras)


# ------------------------------------------------------------------
# CT-BMK2-REOPEN-FROM-OPEN
# ------------------------------------------------------------------


class CTBmk2ReopenFromOpen(unittest.TestCase):
    """FR9 / INV-BMK2-STATE-DEPENDENT-CORRECTION — correction on in-progress."""

    def _in_progress_extras(self) -> dict:
        extras = open_deliverable(ROLE_PLANNING_PASS, _base_extras())
        return advance_deliverable_to_in_progress(extras)

    def test_correction_on_in_progress_increments_reopen_count(self):
        """Correction while in-progress: reopen_count++, stay in-progress."""
        extras = self._in_progress_extras()
        self.assertEqual(extras["reopen_count"], 0)
        self.assertEqual(extras["lifecycle_status"], STATUS_IN_PROGRESS)

        result = apply_correction(extras)

        self.assertEqual(result["reopen_count"], 1)
        self.assertEqual(result["lifecycle_status"], STATUS_IN_PROGRESS)

    def test_correction_does_not_touch_rework_count(self):
        """Correction on in-progress does not change rework_count."""
        extras = self._in_progress_extras()
        result = apply_correction(extras)
        self.assertEqual(result["rework_count"], 0)

    def test_multiple_corrections_accumulate(self):
        """Each correction on an in-progress deliverable increments count."""
        extras = self._in_progress_extras()
        after_1 = apply_correction(extras)
        after_2 = apply_correction(after_1)
        after_3 = apply_correction(after_2)
        self.assertEqual(after_3["reopen_count"], 3)
        self.assertEqual(after_3["lifecycle_status"], STATUS_IN_PROGRESS)


# ------------------------------------------------------------------
# Correction on a declared deliverable (no wake has started it)
# ------------------------------------------------------------------


class CTBmk2CorrectionOnDeclared(unittest.TestCase):
    """FR9 — a correction before any work started is link-only."""

    def test_correction_on_declared_changes_no_counters(self):
        """Declared: no raise, reopen/rework unchanged, stays declared."""
        extras = open_deliverable(ROLE_PLANNING_PASS, _base_extras())
        self.assertEqual(extras["lifecycle_status"], "declared")

        result = apply_correction(extras)

        self.assertEqual(result["reopen_count"], 0)
        self.assertEqual(result["rework_count"], 0)
        self.assertEqual(result["lifecycle_status"], "declared")

    def test_correction_on_unknown_state_still_raises(self):
        """An unknown lifecycle_status is still a conformance error."""
        extras = dict(_base_extras(), lifecycle_status="bogus")
        with self.assertRaises(ConformanceError):
            apply_correction(extras)


# ------------------------------------------------------------------
# CT-BMK2-REWORK-FROM-CLOSED
# ------------------------------------------------------------------


class CTBmk2ReworkFromClosed(unittest.TestCase):
    """FR9 / INV-BMK2-STATE-DEPENDENT-CORRECTION — correction on accepted."""

    def _accepted_extras(self) -> dict:
        extras = open_deliverable(ROLE_PLANNING_PASS, _base_extras())
        extras = advance_deliverable_to_in_progress(extras)
        return close_deliverable(
            caller_track="reflect-worker",
            extras=extras,
            closed_at="2026-12-12T22:00:00Z",
        )

    def test_correction_on_accepted_increments_rework_count(self):
        """Correction after close: rework_count++, reopens to in-progress."""
        extras = self._accepted_extras()
        self.assertEqual(extras["rework_count"], 0)
        self.assertTrue(extras["verified_done"])
        self.assertEqual(extras["lifecycle_status"], STATUS_ACCEPTED)

        result = apply_correction(extras)

        self.assertEqual(result["rework_count"], 1)
        self.assertEqual(result["lifecycle_status"], STATUS_IN_PROGRESS)

    def test_correction_clears_verified_done(self):
        """Rework clears verified_done and closed_at (deliverable reopens)."""
        extras = self._accepted_extras()
        result = apply_correction(extras)
        self.assertFalse(result["verified_done"])
        self.assertIsNone(result["closed_at"])

    def test_correction_does_not_touch_reopen_count(self):
        """Rework does not change reopen_count."""
        extras = self._accepted_extras()
        result = apply_correction(extras)
        self.assertEqual(result["reopen_count"], 0)

    def test_rework_then_re_close(self):
        """After rework, the deliverable can be closed again."""
        extras = self._accepted_extras()
        after_rework = apply_correction(extras)
        self.assertEqual(after_rework["lifecycle_status"], STATUS_IN_PROGRESS)
        after_close = close_deliverable(
            caller_track="reflect-worker",
            extras=after_rework,
            closed_at="2026-12-12T23:00:00Z",
        )
        self.assertEqual(after_close["lifecycle_status"], STATUS_ACCEPTED)
        self.assertTrue(after_close["verified_done"])


# ------------------------------------------------------------------
# CT-BMK2-ACTIVE-TASK-ATTRIBUTION
# ------------------------------------------------------------------


class CTBmk2ActiveTaskAttribution(unittest.TestCase):
    """FR6 — active_task_id set → cost attributed to task."""

    def test_active_task_yaml_attributes_to_task(self):
        """When active-task.yaml is present, attribution kind is 'task'."""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "active-task.yaml"
            p.write_text(
                "active_task_id: task.bmk2-wave2-impl~abcd1234\n",
                encoding="utf-8",
            )
            result = attribute_wake_cost(Path(td), iso_week="2026-W50")
        self.assertEqual(result["kind"], "task")
        self.assertEqual(
            result["task_id"], "task.bmk2-wave2-impl~abcd1234"
        )

    def test_legacy_task_id_field_also_works(self):
        """S-BMK1 task_id key is also accepted for backward compat."""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "active-task.yaml"
            p.write_text(
                "task_id: task.bmk1-wave1-impl~3f293904\n",
                encoding="utf-8",
            )
            result = attribute_wake_cost(Path(td), iso_week="2026-W50")
        self.assertEqual(result["kind"], "task")
        self.assertEqual(result["task_id"], "task.bmk1-wave1-impl~3f293904")

    def test_active_task_id_takes_priority_over_task_id(self):
        """active_task_id wins over task_id when both present."""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "active-task.yaml"
            p.write_text(
                "active_task_id: task.new~abcd5678\ntask_id: task.old~1234\n",
                encoding="utf-8",
            )
            result = attribute_wake_cost(Path(td), iso_week="2026-W50")
        self.assertEqual(result["task_id"], "task.new~abcd5678")


# ------------------------------------------------------------------
# CT-BMK2-AMBIENT-ATTRIBUTION
# ------------------------------------------------------------------


class CTBmk2AmbientAttribution(unittest.TestCase):
    """FR6 / INV-BMK2-TASK-AMBIENT-ATTRIBUTION — no task → ambient bucket."""

    def test_missing_file_attributes_to_ambient(self):
        """When active-task.yaml is absent, attribution kind is 'ambient'."""
        with tempfile.TemporaryDirectory() as td:
            result = attribute_wake_cost(Path(td), iso_week="2026-W50")
        self.assertEqual(result["kind"], "ambient")
        self.assertEqual(result["iso_week"], "2026-W50")

    def test_null_active_task_id_attributes_to_ambient(self):
        """null active_task_id → ambient bucket."""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "active-task.yaml"
            p.write_text(
                "active_task_id: null\n",
                encoding="utf-8",
            )
            result = attribute_wake_cost(Path(td), iso_week="2026-W50")
        self.assertEqual(result["kind"], "ambient")

    def test_empty_file_attributes_to_ambient(self):
        """Empty active-task.yaml → ambient bucket."""
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "active-task.yaml").write_text(
                "", encoding="utf-8"
            )
            result = attribute_wake_cost(Path(td), iso_week="2026-W50")
        self.assertEqual(result["kind"], "ambient")

    def test_ambient_carries_iso_week(self):
        """Ambient attribution result carries the iso_week field."""
        with tempfile.TemporaryDirectory() as td:
            result = attribute_wake_cost(Path(td), iso_week="2026-W51")
        self.assertEqual(result["iso_week"], "2026-W51")

    def test_no_wake_is_unattributed(self):
        """Every wake has an attribution — either task or ambient."""
        with tempfile.TemporaryDirectory() as td:
            result = attribute_wake_cost(Path(td))
        # Either "task" or "ambient" — never missing.
        self.assertIn(result["kind"], {"task", "ambient"})


# ------------------------------------------------------------------
# CT-BMK2-INBOX-LINKAGE-RECORDED
# ------------------------------------------------------------------


class CTBmk2InboxLinkageRecorded(unittest.TestCase):
    """FR7 — planning pass records inbox_messages on deliverable extras."""

    def test_record_inbox_linkage_adds_entry(self):
        """record_inbox_linkage appends an entry to inbox_messages."""
        extras = open_deliverable(ROLE_PLANNING_PASS, _base_extras())
        result = record_inbox_linkage(
            extras=extras,
            msg_path="agent/runtime/tracks/reflect-worker/inbox/"
                     ".consumed/2026-12-12T21-29-04Z-s-bmk2.md",
            linked_at="2026-12-12T21:30:00Z",
            msg_at="2026-12-12T21:29:04Z",
            is_correction=False,
        )
        self.assertIn("inbox_messages", result)
        messages = result["inbox_messages"]
        self.assertEqual(len(messages), 1)
        entry = messages[0]
        self.assertEqual(
            entry["msg_path"],
            "agent/runtime/tracks/reflect-worker/inbox/"
            ".consumed/2026-12-12T21-29-04Z-s-bmk2.md",
        )
        self.assertEqual(entry["linked_at"], "2026-12-12T21:30:00Z")
        self.assertFalse(entry["is_correction"])

    def test_multiple_linkages_accumulate(self):
        """Each call to record_inbox_linkage appends a new entry."""
        extras = open_deliverable(ROLE_PLANNING_PASS, _base_extras())
        after_1 = record_inbox_linkage(
            extras,
            msg_path="inbox/msg1.md",
            linked_at="2026-12-12T21:30:00Z",
            msg_at="2026-12-12T21:28:00Z",
        )
        after_2 = record_inbox_linkage(
            after_1,
            msg_path="inbox/msg2.md",
            linked_at="2026-12-12T22:00:00Z",
            msg_at="2026-12-12T21:55:00Z",
            is_correction=True,
        )
        self.assertEqual(len(after_2["inbox_messages"]), 2)
        self.assertEqual(after_2["inbox_messages"][0]["msg_path"], "inbox/msg1.md")
        self.assertEqual(after_2["inbox_messages"][1]["msg_path"], "inbox/msg2.md")

    def test_correction_linkage_marked(self):
        """Correction messages are flagged is_correction=True."""
        extras = open_deliverable(ROLE_PLANNING_PASS, _base_extras())
        result = record_inbox_linkage(
            extras,
            msg_path="inbox/correction.md",
            linked_at="2026-12-12T22:00:00Z",
            msg_at="2026-12-12T21:58:00Z",
            is_correction=True,
        )
        self.assertTrue(result["inbox_messages"][0]["is_correction"])

    def test_correction_count_from_messages(self):
        """compute_correction_count sums is_correction entries."""
        extras = open_deliverable(ROLE_PLANNING_PASS, _base_extras())
        after_1 = record_inbox_linkage(
            extras, "i/m1.md", "2026-12-12T21:30:00Z",
            "2026-12-12T21:29:00Z", is_correction=False,
        )
        after_2 = record_inbox_linkage(
            after_1, "i/m2.md", "2026-12-12T22:00:00Z",
            "2026-12-12T21:59:00Z", is_correction=True,
        )
        after_3 = record_inbox_linkage(
            after_2, "i/m3.md", "2026-12-12T23:00:00Z",
            "2026-12-12T22:59:00Z", is_correction=True,
        )
        self.assertEqual(
            compute_correction_count(after_3["inbox_messages"]), 2
        )


# ------------------------------------------------------------------
# CT-BMK2-WAIT-TIME
# ------------------------------------------------------------------


class CTBmk2WaitTime(unittest.TestCase):
    """FR8 — wait_time and time_to_done computed correctly."""

    _MSG_AT = "2026-12-12T21:29:04Z"
    _WAKE_START = "2026-12-12T21:30:00Z"   # 56 s after msg_at
    _CLOSED_AT = "2026-12-12T22:30:00Z"    # 3656 s after msg_at

    def _messages(self) -> list:
        return [
            {
                "msg_path": "inbox/msg.md",
                "linked_at": "2026-12-12T21:30:00Z",
                "msg_at": self._MSG_AT,
                "is_correction": False,
            }
        ]

    def test_wait_time_from_msg_at_to_first_wake_start(self):
        """wait_time is seconds from earliest msg_at to first_wake_start."""
        wt = compute_wait_time(self._messages(), self._WAKE_START)
        # 21:30:00 - 21:29:04 = 56 seconds
        self.assertAlmostEqual(wt, 56.0, places=0)

    def test_wait_time_uses_earliest_msg_at(self):
        """wait_time is anchored to the earliest message, not the latest."""
        messages = [
            {
                "msg_path": "inbox/m1.md",
                "linked_at": "2026-12-12T21:30:00Z",
                "msg_at": "2026-12-12T21:00:00Z",  # earlier
                "is_correction": False,
            },
            {
                "msg_path": "inbox/m2.md",
                "linked_at": "2026-12-12T22:00:00Z",
                "msg_at": "2026-12-12T21:50:00Z",  # later
                "is_correction": True,
            },
        ]
        # first_wake_start = 21:30:00; earliest msg_at = 21:00:00 → 1800 s
        wt = compute_wait_time(messages, "2026-12-12T21:30:00Z")
        self.assertAlmostEqual(wt, 1800.0, places=0)

    def test_wait_time_empty_messages_returns_none(self):
        """wait_time is None when inbox_messages is empty."""
        self.assertIsNone(compute_wait_time([], self._WAKE_START))

    def test_time_to_done_from_msg_at_to_closed_at(self):
        """time_to_done is seconds from earliest msg_at to closed_at."""
        ttd = compute_time_to_done(self._messages(), self._CLOSED_AT)
        # 22:30:00 - 21:29:04 = 3656 seconds
        self.assertAlmostEqual(ttd, 3656.0, places=0)

    def test_time_to_done_none_when_not_closed(self):
        """time_to_done is None when closed_at is None."""
        self.assertIsNone(compute_time_to_done(self._messages(), None))

    def test_time_to_done_none_when_no_messages(self):
        """time_to_done is None when inbox_messages is empty."""
        self.assertIsNone(compute_time_to_done([], self._CLOSED_AT))


if __name__ == "__main__":
    unittest.main()
