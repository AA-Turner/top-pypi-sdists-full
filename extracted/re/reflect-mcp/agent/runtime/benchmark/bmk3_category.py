# @scry.bind impl~bmk3cat05  spec.benchmark-category-taxonomy~e49798e3
"""S-BMK3 category taxonomy — public convenience API.

Implements spec.benchmark-category-taxonomy~e49798e3 (S-BMK3).

Re-exports VALID_CATEGORIES and ConformanceError from bmk1_schema,
and provides validate_category() for callers that want a lightweight
standalone category check without constructing a full extras block.

The normative enforcement lives inside validate_task_extras() and
validate_deliverable_extras() in bmk1_schema.py; this module is an
additive layer on top.

Usage::

    from agent.runtime.benchmark.bmk3_category import (
        VALID_CATEGORIES,
        validate_category,
    )

    # Standalone category check:
    validate_category("spec-writing")                     # OK
    validate_category("infrastructure")                   # ConformanceError
    validate_category("ambient", deliverable_id="x")      # ConformanceError
    validate_category("benchmark", benchmark_id=None)     # ConformanceError
    validate_category("benchmark", benchmark_id="bm-1")   # OK
"""

from __future__ import annotations

from typing import Any

from agent.runtime.benchmark.bmk1_schema import (  # noqa: F401
    VALID_CATEGORIES,
    ConformanceError,
)

__all__ = [
    "VALID_CATEGORIES",
    "ConformanceError",
    "validate_category",
]

# Internal sentinel — distinguishes "caller passed None explicitly" from
# "caller did not pass benchmark_id at all".
_UNSET = object()


def validate_category(
    category: Any,
    *,
    deliverable_id: str | None = None,
    benchmark_id: Any = _UNSET,
) -> None:
    """Validate a category value per S-BMK3.

    FR1 / INV-BMK3-ENUM-CLOSED  — value must be in VALID_CATEGORIES.
    FR3 / INV-BMK3-AMBIENT-RESTRICTED — 'ambient' only when
        deliverable_id == 'ambient'.
    FR4 / INV-BMK3-BENCHMARK-RESTRICTED — 'benchmark' only when
        benchmark_id is non-null (checked when benchmark_id is passed).

    Args:
        category: The category value to validate.
        deliverable_id: The record's deliverable_id.  When omitted the
            ambient restriction is not enforced (use the full
            validate_task_extras for complete enforcement).
        benchmark_id: The record's benchmark_id.  When omitted the
            benchmark restriction is not enforced.  Pass ``None``
            explicitly to trigger the FR4 check.

    Raises:
        ConformanceError: on any violation.
    """
    # FR1 / INV-BMK3-ENUM-CLOSED
    if category not in VALID_CATEGORIES:
        raise ConformanceError(
            f"INV-BMK3-ENUM-CLOSED: category {category!r} is not a "
            f"valid S-BMK3 value; must be one of: "
            f"{', '.join(sorted(VALID_CATEGORIES))}"
        )

    # FR3 / INV-BMK3-AMBIENT-RESTRICTED
    if category == "ambient" and deliverable_id is not None:
        if deliverable_id != "ambient":
            raise ConformanceError(
                "INV-BMK3-AMBIENT-RESTRICTED: category='ambient' is "
                "only valid on ambient bucket records "
                "(deliverable_id='ambient'); "
                f"got deliverable_id={deliverable_id!r}"
            )

    # FR4 / INV-BMK3-BENCHMARK-RESTRICTED
    if benchmark_id is not _UNSET:
        if category == "benchmark" and benchmark_id is None:
            raise ConformanceError(
                "INV-BMK3-BENCHMARK-RESTRICTED: category='benchmark' "
                "requires a non-null benchmark_id; got benchmark_id=None"
            )
