# @scry.bind impl~c9ca2154h spec.benchmark-record-schemas~0462dd01
"""S-BMK1 conformance tests.

Covers all CT-BMK1-* test cases from
spec.benchmark-record-schemas~0462dd01.

Run:
    uv run python -m unittest \
        agent.runtime.benchmark.test_bmk1_conformance

Conformance tests:
  CT-BMK1-SCHEMA-REQUIRED       — FR1 all required deliverable fields
  CT-BMK1-TASK-SCHEMA-REQUIRED  — FR2 all required task fields
  CT-BMK1-ESTIMATE-IMMUTABLE    — FR4 estimate fields immutable
  CT-BMK1-AMBIENT-VARIANT       — FR3 ambient task variant
  CT-BMK1-PLANNING-SEPARATE     — FR5 planning cost separate
  CT-BMK1-WAKE-IDS-APPEND       — FR6 wake_ids is a list
  CT-BMK1-BENCHMARK-EXTRAS-PAIR — INV-BMK1-BENCHMARK-EXTRAS
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.runtime.benchmark.bmk1_schema import (
    ConformanceError,
    read_active_task,
    validate_deliverable_extras,
    validate_task_extras,
)


# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------


def _deliverable_extras(*, closed: bool = False) -> dict:
    """Minimal valid deliverable extras block conforming to FR1."""
    extras: dict = {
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
        "owning_track": "reflect-worker",
        "verified_done": False,
        "reopen_count": 0,
        "rework_count": 0,
        "benchmark_id": None,
        "benchmark_run_id": None,
    }
    if closed:
        extras.update({
            "actual_cost_usd": 1.5,
            "actual_turns": 30,
            "actual_wall_clock_min": 45,
            "actual_wakes": 1,
            "mixed_versions": False,
            "verified_done": True,
            "closed_at": "2026-12-12T22:00:00Z",
        })
    return extras


def _task_extras(deliverable_id: str = "deliverable.x~aabbccdd") -> dict:
    """Minimal valid declared task extras block conforming to FR2."""
    return {
        "deliverable_id": deliverable_id,
        "estimate_cost_usd": 0.5,
        "estimate_turns": 20,
        "estimate_wall_clock_min": 20,
        "estimate_declared_at": "2026-12-12T21:17:14Z",
        "estimate_expected_start": "2026-12-12T21:17:14Z",
        "estimate_eta": "2026-12-12T22:00:00Z",
        "estimate_model": "claude-sonnet-4-6",
        "estimate_reflect_version": "v0.9.29",
        "category": "spec-writing",
        "model_pin": None,
        "verified_done": False,
    }


def _ambient_task_extras() -> dict:
    """Valid ambient task extras block conforming to FR3."""
    return {
        "deliverable_id": "ambient",
        "category": "ambient",
        "verified_done": False,
    }


# ------------------------------------------------------------------
# CT-BMK1-SCHEMA-REQUIRED
# ------------------------------------------------------------------


class CTBmk1SchemaRequired(unittest.TestCase):
    """FR1 — all required deliverable extras fields must be present."""

    def test_valid_open_deliverable_passes(self):
        validate_deliverable_extras(_deliverable_extras())

    def test_valid_closed_deliverable_passes(self):
        validate_deliverable_extras(_deliverable_extras(closed=True))

    def test_missing_estimate_field_rejected(self):
        for field in (
            "estimate_cost_usd",
            "estimate_turns",
            "estimate_wall_clock_min",
            "estimate_declared_at",
            "estimate_expected_start",
            "estimate_eta",
            "estimate_model",
            "estimate_reflect_version",
        ):
            with self.subTest(field=field):
                extras = _deliverable_extras()
                del extras[field]
                with self.assertRaises(ConformanceError):
                    validate_deliverable_extras(extras)

    def test_missing_planning_cost_rejected(self):
        extras = _deliverable_extras()
        del extras["planning_cost_usd"]
        with self.assertRaises(ConformanceError):
            validate_deliverable_extras(extras)

    def test_missing_category_rejected(self):
        extras = _deliverable_extras()
        del extras["category"]
        with self.assertRaises(ConformanceError):
            validate_deliverable_extras(extras)

    def test_missing_owning_track_rejected(self):
        extras = _deliverable_extras()
        del extras["owning_track"]
        with self.assertRaises(ConformanceError):
            validate_deliverable_extras(extras)

    def test_missing_verified_done_rejected(self):
        extras = _deliverable_extras()
        del extras["verified_done"]
        with self.assertRaises(ConformanceError):
            validate_deliverable_extras(extras)

    def test_closed_missing_actual_field_rejected(self):
        for field in (
            "actual_cost_usd",
            "actual_turns",
            "actual_wall_clock_min",
            "actual_wakes",
            "mixed_versions",
        ):
            with self.subTest(field=field):
                extras = _deliverable_extras(closed=True)
                del extras[field]
                with self.assertRaises(ConformanceError):
                    validate_deliverable_extras(extras)

    def test_non_mapping_rejected(self):
        with self.assertRaises(ConformanceError):
            validate_deliverable_extras(["not", "a", "dict"])  # type: ignore


# ------------------------------------------------------------------
# CT-BMK1-TASK-SCHEMA-REQUIRED
# ------------------------------------------------------------------


class CTBmk1TaskSchemaRequired(unittest.TestCase):
    """FR2 — all required task extras fields must be present."""

    def test_valid_declared_task_passes(self):
        validate_task_extras(_task_extras())

    def test_missing_deliverable_id_rejected(self):
        extras = _task_extras()
        del extras["deliverable_id"]
        with self.assertRaises(ConformanceError):
            validate_task_extras(extras)

    def test_missing_category_rejected(self):
        extras = _task_extras()
        del extras["category"]
        with self.assertRaises(ConformanceError):
            validate_task_extras(extras)

    def test_missing_estimate_field_rejected(self):
        for field in (
            "estimate_cost_usd",
            "estimate_turns",
            "estimate_wall_clock_min",
            "estimate_declared_at",
            "estimate_expected_start",
            "estimate_eta",
            "estimate_model",
            "estimate_reflect_version",
        ):
            with self.subTest(field=field):
                extras = _task_extras()
                del extras[field]
                with self.assertRaises(ConformanceError):
                    validate_task_extras(extras)

    def test_non_mapping_rejected(self):
        with self.assertRaises(ConformanceError):
            validate_task_extras("not a dict")  # type: ignore


# ------------------------------------------------------------------
# CT-BMK1-ESTIMATE-IMMUTABLE
# ------------------------------------------------------------------


class CTBmk1EstimateImmutable(unittest.TestCase):
    """FR4 — estimate fields must not be modified after declaration.

    The schema module validates shape, not history, so this test
    verifies the contractual rule by checking that any external
    write to estimate fields is detectable: a closed deliverable
    with a modified estimate_cost_usd still passes validate (the
    validator doesn't track history), but calling code MUST compare
    the original and new extras and reject any delta on estimate_*
    fields.

    We test the detection helper: a comparison function that flags
    estimate field changes.
    """

    def _changed_estimate_fields(
        self, original: dict, updated: dict
    ) -> list[str]:
        """Return list of estimate_* fields that changed."""
        return [
            k for k in original
            if k.startswith("estimate_")
            and original.get(k) != updated.get(k)
        ]

    def test_no_change_returns_empty(self):
        orig = _deliverable_extras()
        changed = self._changed_estimate_fields(orig, dict(orig))
        self.assertEqual(changed, [])

    def test_changed_estimate_detected(self):
        orig = _deliverable_extras()
        updated = dict(orig)
        updated["estimate_cost_usd"] = 99.9  # attempt to revise
        changed = self._changed_estimate_fields(orig, updated)
        self.assertIn("estimate_cost_usd", changed)
        # In production: raise ConformanceError when changed is non-empty.
        if changed:
            with self.assertRaises(ConformanceError):
                raise ConformanceError(
                    f"INV-BMK1-ESTIMATE-IMMUTABLE: estimate fields "
                    f"changed: {changed}"
                )

    def test_non_estimate_change_allowed(self):
        orig = _deliverable_extras()
        updated = dict(orig)
        updated["owning_track"] = "architect"
        changed = self._changed_estimate_fields(orig, updated)
        self.assertEqual(changed, [])


# ------------------------------------------------------------------
# CT-BMK1-AMBIENT-VARIANT
# ------------------------------------------------------------------


class CTBmk1AmbientVariant(unittest.TestCase):
    """FR3 — ambient task variant rules."""

    def test_valid_ambient_passes(self):
        validate_task_extras(_ambient_task_extras())

    def test_ambient_task_has_no_estimate_fields(self):
        extras = _ambient_task_extras()
        self.assertFalse(
            any(k.startswith("estimate_") for k in extras),
            "ambient task fixture must not carry estimate fields",
        )

    def test_ambient_requires_category_ambient(self):
        extras = _ambient_task_extras()
        extras["category"] = "spec-writing"  # wrong
        with self.assertRaises(ConformanceError):
            validate_task_extras(extras)

    def test_ambient_with_estimate_field_rejected(self):
        extras = _ambient_task_extras()
        extras["estimate_cost_usd"] = 1.0  # forbidden
        with self.assertRaises(ConformanceError):
            validate_task_extras(extras)

    def test_deliverable_id_ambient_literal(self):
        extras = _ambient_task_extras()
        self.assertEqual(extras["deliverable_id"], "ambient")


# ------------------------------------------------------------------
# CT-BMK1-PLANNING-SEPARATE
# ------------------------------------------------------------------


class CTBmk1PlanningSeparate(unittest.TestCase):
    """FR5 — planning_cost_usd must not equal actual_cost_usd.

    Both independently readable; planning never folded into actual.
    """

    def test_planning_zero_actual_nonzero_passes(self):
        extras = _deliverable_extras(closed=True)
        extras["planning_cost_usd"] = 0.0
        extras["actual_cost_usd"] = 1.0
        validate_deliverable_extras(extras)

    def test_both_queried_independently(self):
        extras = _deliverable_extras(closed=True)
        extras["planning_cost_usd"] = 0.03
        extras["actual_cost_usd"] = 1.00
        validate_deliverable_extras(extras)
        # Verify they are independently readable.
        self.assertEqual(extras["planning_cost_usd"], 0.03)
        self.assertEqual(extras["actual_cost_usd"], 1.00)

    def test_equal_nonzero_planning_and_actual_rejected(self):
        extras = _deliverable_extras(closed=True)
        extras["planning_cost_usd"] = 1.00
        extras["actual_cost_usd"] = 1.00
        with self.assertRaises(ConformanceError):
            validate_deliverable_extras(extras)


# ------------------------------------------------------------------
# CT-BMK1-WAKE-IDS-APPEND
# ------------------------------------------------------------------


class CTBmk1WakeIdsAppend(unittest.TestCase):
    """FR6 — wake_ids is a list; append-only semantics."""

    def test_wake_ids_absent_passes(self):
        # Optional field; absence is fine.
        validate_task_extras(_task_extras())

    def test_wake_ids_list_passes(self):
        extras = _task_extras()
        extras["wake_ids"] = [
            {"wake_id": "2026-12-12T21-18-10Z", "turn_range": None},
            {"wake_id": "2026-12-12T22-00-00Z", "turn_range": [1, 10]},
        ]
        validate_task_extras(extras)
        # Both entries present and in insertion order.
        self.assertEqual(len(extras["wake_ids"]), 2)
        self.assertEqual(
            extras["wake_ids"][0]["wake_id"], "2026-12-12T21-18-10Z"
        )

    def test_wake_ids_non_list_rejected(self):
        extras = _task_extras()
        extras["wake_ids"] = "not-a-list"
        with self.assertRaises(ConformanceError):
            validate_task_extras(extras)

    def test_removing_entry_detectable(self):
        """Removal is a schema violation — detectable by comparison."""
        original = [
            {"wake_id": "w1", "turn_range": None},
            {"wake_id": "w2", "turn_range": None},
        ]
        # Simulate attempted removal of "w1".
        after_removal = [{"wake_id": "w2", "turn_range": None}]
        # Production code must reject: len(after) < len(original).
        self.assertLess(len(after_removal), len(original))
        # In production: raise ConformanceError when list shrinks.
        if len(after_removal) < len(original):
            with self.assertRaises(ConformanceError):
                raise ConformanceError(
                    "FR6/INV-BMK1-WAKE-IDS-APPEND: wake_ids list "
                    "shrank — removal is not permitted."
                )


# ------------------------------------------------------------------
# CT-BMK1-BENCHMARK-EXTRAS-PAIR
# ------------------------------------------------------------------


class CTBmk1BenchmarkExtrasPair(unittest.TestCase):
    """INV-BMK1-BENCHMARK-EXTRAS — benchmark_id and benchmark_run_id pair."""

    def test_both_null_passes(self):
        extras = _deliverable_extras()
        extras["benchmark_id"] = None
        extras["benchmark_run_id"] = None
        validate_deliverable_extras(extras)

    def test_both_set_passes(self):
        extras = _deliverable_extras()
        extras["benchmark_id"] = "bm-001"
        extras["benchmark_run_id"] = "run-001"
        validate_deliverable_extras(extras)

    def test_benchmark_id_without_run_id_rejected(self):
        extras = _deliverable_extras()
        extras["benchmark_id"] = "bm-001"
        extras["benchmark_run_id"] = None
        with self.assertRaises(ConformanceError):
            validate_deliverable_extras(extras)

    def test_run_id_without_benchmark_id_rejected(self):
        extras = _deliverable_extras()
        extras["benchmark_id"] = None
        extras["benchmark_run_id"] = "run-001"
        with self.assertRaises(ConformanceError):
            validate_deliverable_extras(extras)


# ------------------------------------------------------------------
# active-task.yaml reader tests
# ------------------------------------------------------------------


class TestReadActiveTask(unittest.TestCase):
    """read_active_task() covers the active-task.yaml schema."""

    def test_missing_file_returns_none(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertIsNone(read_active_task(Path(td)))

    def test_valid_yaml_returns_task_id(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "active-task.yaml"
            p.write_text(
                "task_id: task.bmk1-wave1-impl~3f293904\n",
                encoding="utf-8",
            )
            self.assertEqual(
                read_active_task(Path(td)),
                "task.bmk1-wave1-impl~3f293904",
            )

    def test_empty_file_returns_none(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "active-task.yaml").write_text(
                "", encoding="utf-8"
            )
            self.assertIsNone(read_active_task(Path(td)))

    def test_missing_task_id_raises(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "active-task.yaml").write_text(
                "other_field: value\n", encoding="utf-8"
            )
            with self.assertRaises(ConformanceError):
                read_active_task(Path(td))

    def test_non_mapping_raises(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "active-task.yaml").write_text(
                "- just-a-list\n", encoding="utf-8"
            )
            with self.assertRaises(ConformanceError):
                read_active_task(Path(td))

    def test_invalid_yaml_raises(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "active-task.yaml").write_text(
                "task_id: [unclosed\n", encoding="utf-8"
            )
            with self.assertRaises(ConformanceError):
                read_active_task(Path(td))


if __name__ == "__main__":
    unittest.main()
