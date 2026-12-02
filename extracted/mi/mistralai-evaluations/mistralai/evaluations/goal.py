from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, StrictFloat, StrictInt, model_validator

Operator = Literal["gte", "lte", "between"]
# The statistics a per-record ``Evaluator`` goal may target with ``metric``.
Metric = Literal["avg", "min", "max", "std"]
STATISTIC_GOAL_METRICS: tuple[str, ...] = ("avg", "min", "max", "std")

# Strict numeric: rejects bool and string coercion
StrictNumeric = StrictFloat | StrictInt


class GoalSpec(BaseModel):
    """Serializable goal specification. Sent to the backend as part of evaluator definitions.

    A goal is a pure **gate** (``gte``/``lte``/``between``). Which way is *better* is not a goal
    property — it lives on the ``Evaluator`` as ``direction`` (metric semantics), so a goal never
    carries a direction.

    ``metric`` names the number the goal checks. On a per-record ``Evaluator``, a statistic (``avg``,
    ``min``, ``max`` or ``std``, checked by the evaluator). On a ``RunEvaluator``, the name of one of its
    score's ``metrics``; ``None`` checks the score's ``value``.

    ``min_coverage`` (per-record ``Evaluator`` goals only) also fails the goal when the successful scores
    cover less than this share (0 to 1) of the expected scores: records x generations x ``num_scores``.
    A score is missing when the task failed on its record or the scorer raised.
    """

    operator: Operator | None = None
    value: StrictNumeric | None = None
    min: StrictNumeric | None = None
    max: StrictNumeric | None = None
    metric: str | None = None
    min_coverage: StrictNumeric | None = None

    @model_validator(mode="after")
    def _validate_fields(self) -> GoalSpec:
        if self.min_coverage is not None and not 0 <= self.min_coverage <= 1:
            msg = "min_coverage must be between 0 and 1"
            raise ValueError(msg)
        if self.operator in ("gte", "lte") and self.value is None:
            msg = f"operator '{self.operator}' requires a numeric value"
            raise ValueError(msg)
        if self.operator == "between":
            if self.min is None or self.max is None:
                msg = "operator 'between' requires both min and max"
                raise ValueError(msg)
            if self.min > self.max:
                msg = f"min ({self.min}) must be <= max ({self.max})"
                raise ValueError(msg)
        return self

    def covers(self, coverage: float | None) -> bool:
        """Whether ``coverage`` (successful / expected scores) meets ``min_coverage``.

        True without ``min_coverage``, or when the coverage is unknown (statistics without counters).
        """
        return self.min_coverage is None or coverage is None or coverage >= self.min_coverage

    def evaluate(self, score_value: float | int) -> bool | None:
        """Evaluate this spec against a numeric score value.

        Returns None if not evaluable (no operator set).
        """
        if self.operator is None:
            return None
        if isinstance(score_value, bool) or not isinstance(score_value, int | float):
            return False
        if self.operator == "gte":
            assert isinstance(self.value, int | float)
            return score_value >= self.value
        if self.operator == "lte":
            assert isinstance(self.value, int | float)
            return score_value <= self.value
        if self.operator == "between":
            assert self.min is not None and self.max is not None
            return self.min <= score_value <= self.max
        return None


class Goal:
    """Factory for goal specifications."""

    @staticmethod
    def gte(value: float, *, metric: str | None = None, min_coverage: float | None = None) -> GoalSpec:
        """Gate: score must be >= value (a floor).

        ``min_coverage`` also fails the goal when the successful scores cover less than this share of the
        expected scores (per-record ``Evaluator`` goals only).
        """
        return GoalSpec(operator="gte", value=value, metric=metric, min_coverage=min_coverage)

    @staticmethod
    def lte(value: float, *, metric: str | None = None, min_coverage: float | None = None) -> GoalSpec:
        """Gate: score must be <= value (a ceiling). ``min_coverage``: see :meth:`gte`."""
        return GoalSpec(operator="lte", value=value, metric=metric, min_coverage=min_coverage)

    @staticmethod
    def between(
        min_val: float, max_val: float, *, metric: str | None = None, min_coverage: float | None = None
    ) -> GoalSpec:
        """Gate: score must be between min_val and max_val (inclusive). ``min_coverage``: see :meth:`gte`."""
        return GoalSpec(operator="between", min=min_val, max=max_val, metric=metric, min_coverage=min_coverage)


def check_statistic_goal_metric(evaluator_name: str, goal: GoalSpec | None) -> None:
    """A per-record evaluator goal may only target one of ``STATISTIC_GOAL_METRICS``."""
    if goal is None or goal.metric is None or goal.metric in STATISTIC_GOAL_METRICS:
        return
    msg = (
        f"evaluator '{evaluator_name}': unsupported metric '{goal.metric}', "
        f"must be one of: {', '.join(sorted(STATISTIC_GOAL_METRICS))}"
    )
    raise ValueError(msg)
