"""Run evaluator metrics: the named numbers a ``RunEvaluator`` score returns next to its ``value``.

A run evaluator's goals, display formats and directions each target the main value (no ``metric``) or one
metric by name. Metric names are only known when the scorer runs, so a target is never checked against them
at declaration: a goal on a missing metric fails at run time, a display or a direction on one is ignored.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, StringConstraints

MAX_RUN_METRICS = 100
MAX_METRIC_NAME_LENGTH = 100
# The main value's name in goal results; a metric cannot take it.
VALUE_TARGET = "value"

DirectionName = Literal["maximize", "minimize"]


def check_metric_name(name: str) -> str:
    if not 1 <= len(name) <= MAX_METRIC_NAME_LENGTH:
        msg = f"a metric name is a string of 1 to {MAX_METRIC_NAME_LENGTH} characters, got {name!r}"
        raise ValueError(msg)
    if name == VALUE_TARGET:
        msg = f"'{VALUE_TARGET}' is reserved for the main value and cannot name a metric"
        raise ValueError(msg)
    return name


MetricName = Annotated[
    str,
    StringConstraints(min_length=1, max_length=MAX_METRIC_NAME_LENGTH),
    AfterValidator(check_metric_name),
]


def validate_metrics(metrics: Any) -> Any:
    """``Score.metrics``: at most ``MAX_RUN_METRICS`` finite numbers (not booleans), with valid names.

    Also reads the wire shape (an ordered list of ``{"name", "value"}``, or None when absent)."""
    if metrics is None:
        return {}
    if isinstance(metrics, list):
        metrics = {entry["name"]: entry["value"] for entry in metrics}
    if not isinstance(metrics, dict):
        return metrics
    if len(metrics) > MAX_RUN_METRICS:
        msg = f"a score has at most {MAX_RUN_METRICS} metrics, got {len(metrics)}"
        raise ValueError(msg)
    for name, value in metrics.items():
        if not isinstance(name, str) or not 1 <= len(name) <= MAX_METRIC_NAME_LENGTH:
            msg = f"a metric name is a string of 1 to {MAX_METRIC_NAME_LENGTH} characters, got {name!r}"
            raise ValueError(msg)
        check_metric_name(name)
        if isinstance(value, bool) or not isinstance(value, int | float):
            msg = f"metric '{name}' must be a number, got {type(value).__name__}"
            raise ValueError(msg)
        try:
            as_float = float(value)
        except OverflowError:
            msg = f"metric '{name}' must fit in a float, got an integer of {value.bit_length()} bits"
            raise ValueError(msg) from None
        if not math.isfinite(as_float):
            msg = f"metric '{name}' must be finite, got {value}"
            raise ValueError(msg)
    return metrics


class Direction(BaseModel):
    """Which way a number of a ``RunEvaluator`` improves: its main value (no ``metric``) or one metric.

    Build it with ``Direction.maximize(metric="recall")`` or ``Direction.minimize(metric="missing")``. AI Studio
    uses it to color the change between runs. A metric's direction is never inferred from its goals.
    """

    direction: DirectionName
    metric: MetricName | None = None

    @staticmethod
    def maximize(*, metric: str | None = None) -> Direction:
        """Higher is better."""
        return Direction(direction="maximize", metric=metric)

    @staticmethod
    def minimize(*, metric: str | None = None) -> Direction:
        """Lower is better."""
        return Direction(direction="minimize", metric=metric)


def check_unique_targets(evaluator_name: str, targets: Sequence[str | None], label: str) -> None:
    """At most one entry for the main value (``None``) and one per metric name."""
    seen: set[str | None] = set()
    for target in targets:
        if target in seen:
            what = "the main value" if target is None else f"metric '{target}'"
            msg = f"run evaluator '{evaluator_name}': two {label} target {what}; declare at most one per target"
            raise ValueError(msg)
        seen.add(target)
