# @scry.bind impl~bmk3ct01  spec.benchmark-category-taxonomy~e49798e3
"""S-BMK3 conformance tests.

Covers all CT-BMK3-* test cases from
spec.benchmark-category-taxonomy~e49798e3.

Run:
    uv run python -m unittest \
        agent.runtime.benchmark.test_bmk3_conformance

Also run S-BMK1 suite to verify no regressions:
    uv run python -m unittest \
        agent.runtime.benchmark.test_bmk1_conformance

Conformance tests:
  CT-BMK3-ENUM-VALID          — FR1 all 8 valid categories accepted
  CT-BMK3-ENUM-INVALID        — FR1 invalid value rejected
  CT-BMK3-AMBIENT-RESTRICTION — FR3 declared task can't use ambient
  CT-BMK3-BENCHMARK-RESTRICTION — FR4 benchmark needs benchmark_id
  CT-BMK3-DOMINANT-RULE       — FR2 dominant category accepted as-is
"""

from __future__ import annotations

import unittest

from agent.runtime.benchmark.bmk1_schema import (
    ConformanceError,
    validate_task_extras,
)
from agent.runtime.benchmark.bmk3_category import (
    VALID_CATEGORIES,
    validate_category,
)


# ------------------------------------------------------------------
# Fixtures (must not duplicate bmk1_schema test state)
# ------------------------------------------------------------------


def _declared_task(category: str = "spec-writing") -> dict:
    """Minimal valid declared task for S-BMK3 category tests."""
    return {
        "deliverable_id": "deliverable.bmk3-test~aabbccdd",
        "estimate_cost_usd": 0.5,
        "estimate_turns": 20,
        "estimate_wall_clock_min": 20,
        "estimate_declared_at": "2026-12-12T21:30:00Z",
        "estimate_expected_start": "2026-12-12T21:30:00Z",
        "estimate_eta": "2026-12-12T22:30:00Z",
        "estimate_model": "claude-sonnet-4-6",
        "estimate_reflect_version": "v0.9.29",
        "category": category,
        "verified_done": False,
    }


def _ambient_task() -> dict:
    """Valid ambient task (no estimate fields)."""
    return {
        "deliverable_id": "ambient",
        "category": "ambient",
        "verified_done": False,
    }


def _benchmark_task(*, benchmark_id: str | None = "bm-001") -> dict:
    """Declared task with category='benchmark'."""
    extras = _declared_task(category="benchmark")
    extras["benchmark_id"] = benchmark_id
    return extras


# ------------------------------------------------------------------
# CT-BMK3-ENUM-VALID
# ------------------------------------------------------------------


class CTBmk3EnumValid(unittest.TestCase):
    """FR1 — all 8 valid category values must be accepted."""

    def test_all_valid_categories_accepted_by_validate_category(self):
        """validate_category accepts every member of VALID_CATEGORIES."""
        for cat in VALID_CATEGORIES:
            with self.subTest(category=cat):
                if cat == "ambient":
                    # Ambient must pass deliverable_id="ambient" for
                    # the FR3 restriction check.
                    validate_category(cat, deliverable_id="ambient")
                elif cat == "benchmark":
                    # Benchmark requires a non-null benchmark_id.
                    validate_category(cat, benchmark_id="bm-001")
                else:
                    validate_category(cat)

    def test_declared_non_benchmark_categories_accepted_by_task_validator(
        self,
    ):
        """Non-ambient, non-benchmark categories pass validate_task_extras."""
        declared_cats = [
            "spec-writing",
            "code-shipping",
            "design",
            "investigation",
            "review",
            "ops",
        ]
        for cat in declared_cats:
            with self.subTest(category=cat):
                validate_task_extras(_declared_task(cat))

    def test_ambient_category_accepted_on_ambient_task(self):
        """'ambient' is accepted when deliverable_id='ambient'."""
        validate_task_extras(_ambient_task())

    def test_benchmark_category_accepted_with_non_null_benchmark_id(self):
        """'benchmark' is accepted when benchmark_id is non-null."""
        validate_task_extras(_benchmark_task(benchmark_id="run-42"))

    def test_valid_categories_set_has_exactly_eight_members(self):
        """VALID_CATEGORIES must contain exactly 8 values (FR1)."""
        self.assertEqual(len(VALID_CATEGORIES), 8)

    def test_expected_values_present(self):
        """Spot-check: all 8 named values are in VALID_CATEGORIES."""
        expected = {
            "spec-writing",
            "code-shipping",
            "design",
            "investigation",
            "review",
            "ops",
            "ambient",
            "benchmark",
        }
        self.assertEqual(VALID_CATEGORIES, expected)


# ------------------------------------------------------------------
# CT-BMK3-ENUM-INVALID
# ------------------------------------------------------------------


class CTBmk3EnumInvalid(unittest.TestCase):
    """FR1 / INV-BMK3-ENUM-CLOSED — invalid category values rejected."""

    def test_infrastructure_rejected_by_validate_category(self):
        """'infrastructure' is not a valid S-BMK3 category."""
        with self.assertRaises(ConformanceError) as ctx:
            validate_category("infrastructure")
        self.assertIn("INV-BMK3-ENUM-CLOSED", str(ctx.exception))

    def test_infrastructure_rejected_by_task_validator(self):
        """validate_task_extras rejects 'infrastructure'."""
        extras = _declared_task("infrastructure")
        with self.assertRaises(ConformanceError) as ctx:
            validate_task_extras(extras)
        self.assertIn("INV-BMK3-ENUM-CLOSED", str(ctx.exception))

    def test_ad_hoc_values_rejected(self):
        """Other plausible-but-invalid values are rejected."""
        invalid = [
            "deploy",
            "feature",
            "bug-fix",
            "research",
            "testing",
            "",
            "SPEC-WRITING",  # case-sensitive
        ]
        for bad in invalid:
            with self.subTest(category=bad):
                with self.assertRaises(ConformanceError):
                    validate_category(bad)


# ------------------------------------------------------------------
# CT-BMK3-AMBIENT-RESTRICTION
# ------------------------------------------------------------------


class CTBmk3AmbientRestriction(unittest.TestCase):
    """FR3 / INV-BMK3-AMBIENT-RESTRICTED — 'ambient' on declared task."""

    def test_declared_task_with_ambient_category_rejected(self):
        """Non-ambient task (deliverable_id != 'ambient') with
        category='ambient' is rejected by validate_task_extras."""
        extras = _declared_task("spec-writing")
        extras["category"] = "ambient"
        # deliverable_id is "deliverable.bmk3-test~aabbccdd" (non-ambient)
        with self.assertRaises(ConformanceError) as ctx:
            validate_task_extras(extras)
        self.assertIn("INV-BMK3-AMBIENT-RESTRICTED", str(ctx.exception))

    def test_validate_category_rejects_ambient_on_non_ambient_id(self):
        """validate_category rejects 'ambient' when deliverable_id is set
        to a non-ambient value."""
        with self.assertRaises(ConformanceError) as ctx:
            validate_category(
                "ambient",
                deliverable_id="deliverable.foo~aabbccdd",
            )
        self.assertIn("INV-BMK3-AMBIENT-RESTRICTED", str(ctx.exception))

    def test_ambient_on_ambient_deliverable_still_passes(self):
        """Confirm ambient bucket tasks are unaffected by this check."""
        validate_task_extras(_ambient_task())
        validate_category("ambient", deliverable_id="ambient")


# ------------------------------------------------------------------
# CT-BMK3-BENCHMARK-RESTRICTION
# ------------------------------------------------------------------


class CTBmk3BenchmarkRestriction(unittest.TestCase):
    """FR4 / INV-BMK3-BENCHMARK-RESTRICTED — 'benchmark' + null id."""

    def test_benchmark_with_null_benchmark_id_rejected_by_task_validator(
        self,
    ):
        """validate_task_extras rejects benchmark category when
        benchmark_id is None."""
        extras = _benchmark_task(benchmark_id=None)
        with self.assertRaises(ConformanceError) as ctx:
            validate_task_extras(extras)
        self.assertIn(
            "INV-BMK3-BENCHMARK-RESTRICTED", str(ctx.exception)
        )

    def test_benchmark_with_absent_benchmark_id_rejected(self):
        """When benchmark_id key is absent (not set), None is implied
        and benchmark category is rejected."""
        extras = _declared_task("benchmark")
        # benchmark_id key not present → extras.get returns None
        self.assertNotIn("benchmark_id", extras)
        with self.assertRaises(ConformanceError) as ctx:
            validate_task_extras(extras)
        self.assertIn(
            "INV-BMK3-BENCHMARK-RESTRICTED", str(ctx.exception)
        )

    def test_validate_category_rejects_benchmark_with_null_id(self):
        """Standalone validate_category also enforces FR4."""
        with self.assertRaises(ConformanceError) as ctx:
            validate_category("benchmark", benchmark_id=None)
        self.assertIn(
            "INV-BMK3-BENCHMARK-RESTRICTED", str(ctx.exception)
        )

    def test_benchmark_with_non_null_benchmark_id_passes(self):
        """Non-null benchmark_id clears the FR4 restriction."""
        validate_task_extras(_benchmark_task(benchmark_id="bm-run-99"))
        validate_category("benchmark", benchmark_id="bm-run-99")


# ------------------------------------------------------------------
# CT-BMK3-DOMINANT-RULE
# ------------------------------------------------------------------


class CTBmk3DominantRule(unittest.TestCase):
    """FR2 — dominant category for multi-category work."""

    def test_code_shipping_on_migration_task_accepted(self):
        """A task that deploys a migration is 'code-shipping' (not ops).
        Validation accepts any valid category value; dominant-rule
        assignment is a human judgement call, not a constraint check."""
        # The validation layer must not reject this assignment.
        validate_task_extras(_declared_task("code-shipping"))

    def test_spec_writing_on_hybrid_task_accepted(self):
        """A task that writes + reviews a spec is 'spec-writing'."""
        validate_task_extras(_declared_task("spec-writing"))

    def test_ops_on_infrastructure_task_accepted(self):
        """A pure config/infrastructure task is 'ops'."""
        validate_task_extras(_declared_task("ops"))

    def test_dominant_rule_does_not_add_new_enum_values(self):
        """FR2 dominant-rule does not expand the enum; only valid values
        are accepted even when work spans two categories."""
        # Confirm the validator remains closed after FR2 exercised.
        with self.assertRaises(ConformanceError):
            validate_category("code-shipping+ops")  # not a valid value


if __name__ == "__main__":
    unittest.main()
