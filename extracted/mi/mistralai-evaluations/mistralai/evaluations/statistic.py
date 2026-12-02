"""Declarative run-level statistics for evaluators.

A statistic spec is a serializable declaration of *one* run-level value derived from an evaluator's
per-record scores. Specs are a **discriminated union** keyed by ``kind`` so new statistic kinds can
be added as typed variants without piling optional fields onto one model. ``Evaluator.statistics``
is the complete ordered list; the first effective statistic is the evaluator's headline value for
compact display.

Three families ship today:

- **Numeric reductions** over a single scalar score series: ``avg``/``sum``/``min``/``max``/``std``/
  ``count`` and an arbitrary ``percentile(p)``. ``avg`` can be weighted per score: the weight is read
  from the score ``metadata`` under ``weight_key``.
- **Classification metrics** over ``(expected, predicted)`` label pairs: ``precision``/``recall``/
  ``f1``. The predicted label is the score ``value``; the expected label is read from the score
  ``metadata`` under ``expected_key``.
- **Pass statistics** over the generations of each record (``pass_at``/``pass_k``, i.e. pass@k and
  pass^k): the generations of one output record are counted (a generation scored several times counts
  once, on the mean of its successful scores), and a record with fewer than ``k`` generations with a
  successful score is excluded. ``k=None`` means the run's ``num_generations`` and is
  resolved before the declaration is sent or computed.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StrictFloat, StrictInt, model_validator

from mistralai.evaluations.goal import GoalSpec

# The scalar numeric reductions. ``percentile`` is a separate variant (it carries a parameter). A
# rate is intentionally absent: it is numerically ``avg`` over 0/1 scores.
NumericStatisticKind = Literal["avg", "sum", "min", "max", "std", "count"]

# Classification metrics computed from a confusion matrix over ``(expected, predicted)`` label pairs.
ClassificationStatisticKind = Literal["precision", "recall", "f1"]

# Pass statistics over the grouped generations of each record: ``pass_at`` is pass@k
# (probability at least one of k generations passes), ``pass_k`` is pass^k (all k pass).
PassStatisticKind = Literal["pass_at", "pass_k"]

# Multi-class averaging schemes (scikit-learn names). Omitted for a binary metric, which instead
# names the ``positive_label`` to score against.
AverageMethod = Literal["macro", "micro", "weighted"]

# Strict numeric: rejects bool and string coercion (matches goal.py).
StrictNumeric = StrictFloat | StrictInt


def percentile_id(p: float | int) -> str:
    """Canonical, stable identifier for a percentile statistic (``p50``, ``p95``, ``p99.9``).

    ``{:g}`` normalizes ``50`` and ``50.0`` to the same ``p50`` so declarations that differ only by
    int/float spelling are recognized as duplicates.
    """
    return f"p{p:g}"


def weighted_avg_id(weight_key: str) -> str:
    """Canonical identifier for an ``avg`` weighted by ``weight_key`` (``avg_by(cells)``).

    The key is kept verbatim (metadata keys may contain spaces or punctuation), so a weighted and a
    plain ``avg`` (or two weighted ones with different keys) can be declared side by side.
    """
    return f"avg_by({weight_key})"


def pass_statistic_id(kind: PassStatisticKind, k: int) -> str:
    """Canonical identifier for a pass statistic (``pass_at_5``, ``pass_k_3``), like Inspect's
    ``pass_at(k=5)`` logged as ``pass_at_5``."""
    return f"{kind}_{k}"


def _validate_statistic_goal(goal: GoalSpec | None) -> None:
    # A statistic-level goal targets the statistic it is attached to; a ``metric`` on it would be
    # ambiguous. The legacy ``metric`` field is only for the deprecated ``aggregate_goal`` path.
    if goal is not None and goal.metric is not None:
        msg = "a statistic-level goal must not set 'metric'; it targets its own statistic"
        raise ValueError(msg)


class SimpleNumericStatisticSpec(BaseModel):
    """A scalar numeric reduction (``avg``/``sum``/``min``/``max``/``std``/``count``).

    ``weight_key`` (``avg`` only) turns the mean into a weighted mean, ``sum(w * x) / sum(w)``, where
    each score's weight ``w`` is read from its ``metadata`` under that key. Scores whose weight is
    missing, non-numeric or negative are left out of that statistic.
    """

    kind: NumericStatisticKind
    weight_key: str | None = None
    goal: GoalSpec | None = None

    @model_validator(mode="after")
    def _validate(self) -> SimpleNumericStatisticSpec:
        if self.weight_key is not None:
            if self.kind != "avg":
                msg = f"'weight_key' is only supported on the 'avg' statistic, not '{self.kind}'"
                raise ValueError(msg)
            if not self.weight_key:
                msg = "'weight_key' must be a non-empty metadata key"
                raise ValueError(msg)
        _validate_statistic_goal(self.goal)
        return self

    @property
    def id(self) -> str:
        """The canonical, stable result identifier: ``kind``, or ``avg_by(<weight_key>)`` when weighted."""
        if self.weight_key is not None:
            return weighted_avg_id(self.weight_key)
        return self.kind


class PercentileStatisticSpec(BaseModel):
    """The ``p``-th percentile (``0 <= p <= 100``), computed with the type-7 algorithm."""

    kind: Literal["percentile"] = "percentile"
    percentile: StrictNumeric
    goal: GoalSpec | None = None

    @model_validator(mode="after")
    def _validate(self) -> PercentileStatisticSpec:
        if not 0 <= self.percentile <= 100:
            msg = f"percentile must be in [0, 100], got {self.percentile}"
            raise ValueError(msg)
        _validate_statistic_goal(self.goal)
        return self

    @property
    def id(self) -> str:
        """The canonical, stable result identifier (``p50``, ``p95``, ``p99.9``)."""
        return percentile_id(self.percentile)


class ClassificationStatisticSpec(BaseModel):
    """A classification metric (``precision``/``recall``/``f1``) over ``(expected, predicted)`` pairs.

    The predicted label is the score ``value``; the expected label is read from the score ``metadata``
    under ``expected_key`` (default ``"expected"``). Provide **exactly one** of ``positive_label`` (a
    binary metric scored against that one class) or ``average`` (a multi-class averaging scheme).

    ``labels`` pins the class universe: multi-class ``macro``/``weighted`` averages depend on which
    classes exist, so filtering a run (which can drop a class from the subset) would otherwise move
    the denominator. Pinning keeps the value stable and comparable across filtered views.
    """

    kind: ClassificationStatisticKind
    positive_label: str | None = None
    average: AverageMethod | None = None
    expected_key: str = "expected"
    labels: list[str] | None = None
    goal: GoalSpec | None = None

    @model_validator(mode="after")
    def _validate(self) -> ClassificationStatisticSpec:
        if (self.positive_label is None) == (self.average is None):
            msg = "a classification statistic requires exactly one of 'positive_label' (binary) or 'average'"
            raise ValueError(msg)
        _validate_statistic_goal(self.goal)
        return self

    @property
    def id(self) -> str:
        """The canonical, stable result identifier.

        Binary metrics use the bare ``kind`` (``precision``); multi-class metrics suffix the averaging
        scheme (``f1_macro``) so several averages of the same kind can coexist without colliding.
        """
        if self.average is not None:
            return f"{self.kind}_{self.average}"
        return self.kind


class PassStatisticSpec(BaseModel):
    """A pass statistic over the generations of each output record (``pass_at`` = pass@k,
    ``pass_k`` = pass^k).

    A pass statistic counts GENERATIONS, not scores (the compute path receives the record id and the
    generation id of each score). A generation scored several times (``num_scores > 1``) takes the
    mean of its successful numeric scores and passes when that mean is ``>= threshold``. With ``n``
    generations that have a successful score and ``c`` passing ones on one record, ``pass_at``
    contributes ``1 - C(n-c, k)/C(n, k)`` and ``pass_k`` contributes ``C(c, k)/C(n, k)`` (the
    unbiased Codex / tau-bench estimators; with ``n = k`` they reduce to "any passed" / "all
    passed"). Records with ``n < k`` are excluded, so a record with an errored generation (no
    successful score) drops out when ``k = num_generations``. The statistic value is the mean over
    the included records, with ``sample_count`` = their number (``null`` when none).

    ``k=None`` means the run's ``num_generations``; it is resolved to an explicit integer before the
    declaration is sent to the backend or used to compute statistics (the backend rejects ``None``).
    """

    kind: PassStatisticKind
    k: StrictInt | None = None
    threshold: StrictNumeric
    goal: GoalSpec | None = None

    @model_validator(mode="after")
    def _validate(self) -> PassStatisticSpec:
        if self.k is not None and self.k < 1:
            msg = f"'k' must be an integer >= 1 (or None for the run's num_generations), got {self.k}"
            raise ValueError(msg)
        _validate_statistic_goal(self.goal)
        return self

    @property
    def id(self) -> str:
        """The canonical, stable result identifier (``pass_at_5``, ``pass_k_3``).

        With ``k=None`` (not yet resolved to the run's ``num_generations``) the id is the placeholder
        ``pass_at_num_generations`` / ``pass_k_num_generations``.
        """
        if self.k is None:
            return f"{self.kind}_num_generations"
        return pass_statistic_id(self.kind, self.k)


# The declarative statistic contract: a discriminated union keyed by ``kind``. New kinds join here as
# typed variants; each exposes only the fields valid for that variant.
StatisticSpec = Annotated[
    SimpleNumericStatisticSpec | PercentileStatisticSpec | ClassificationStatisticSpec | PassStatisticSpec,
    Field(discriminator="kind"),
]


def resolve_pass_statistic_k(
    statistics: list[StatisticSpec] | None, num_generations: int
) -> list[StatisticSpec] | None:
    """Resolve every pass statistic's ``k=None`` to ``num_generations``.

    Applied where the run's ``num_generations`` is known, before the declaration is persisted or
    used to compute statistics, so the backend always receives an explicit ``k``. ``None`` (omitted
    declaration) stays ``None``; specs that are not pass statistics are returned unchanged.
    """
    if statistics is None:
        return None
    resolved = [
        spec.model_copy(update={"k": num_generations})
        if isinstance(spec, PassStatisticSpec) and spec.k is None
        else spec
        for spec in statistics
    ]
    # ``pass_at()`` next to ``pass_at(k=3)`` only collide once k is known: catch it here, with the
    # cause, instead of a duplicate-statistic error from the backend.
    pass_ids = [
        pass_statistic_id(spec.kind, spec.k if spec.k is not None else num_generations)
        for spec in resolved
        if isinstance(spec, PassStatisticSpec)
    ]
    duplicates = sorted({pass_id for pass_id in pass_ids if pass_ids.count(pass_id) > 1})
    if duplicates:
        msg = (
            f"duplicate statistic(s) {', '.join(duplicates)}: a pass statistic with k=None takes the run's "
            f"num_generations ({num_generations}), which another declaration already sets explicitly"
        )
        raise ValueError(msg)
    return resolved


class Statistic:
    """Factory for run-level statistic declarations.

    ``Median`` is intentionally not a distinct kind: it is ``Statistic.percentile(50)``.
    """

    @staticmethod
    def avg(*, weight_key: str | None = None, goal: GoalSpec | None = None) -> SimpleNumericStatisticSpec:
        """Arithmetic mean of the numeric scores, every score weighing 1.

        Pass ``weight_key`` for a weighted mean, ``sum(w * x) / sum(w)``: each score's weight is read
        from its ``metadata`` under that key (e.g. the number of fields a record has, so the mean of
        per-record accuracies becomes the share of correct fields over the whole run). Scores with a
        missing, non-numeric or negative weight are left out. Its id is ``avg_by(<weight_key>)``.
        """
        return SimpleNumericStatisticSpec(kind="avg", weight_key=weight_key, goal=goal)

    @staticmethod
    def sum(*, goal: GoalSpec | None = None) -> SimpleNumericStatisticSpec:
        """Sum of the numeric scores (e.g. a total number of failures)."""
        return SimpleNumericStatisticSpec(kind="sum", goal=goal)

    @staticmethod
    def min(*, goal: GoalSpec | None = None) -> SimpleNumericStatisticSpec:
        """Smallest numeric score."""
        return SimpleNumericStatisticSpec(kind="min", goal=goal)

    @staticmethod
    def max(*, goal: GoalSpec | None = None) -> SimpleNumericStatisticSpec:
        """Largest numeric score."""
        return SimpleNumericStatisticSpec(kind="max", goal=goal)

    @staticmethod
    def std(*, goal: GoalSpec | None = None) -> SimpleNumericStatisticSpec:
        """Population standard deviation of the numeric scores."""
        return SimpleNumericStatisticSpec(kind="std", goal=goal)

    @staticmethod
    def count(*, goal: GoalSpec | None = None) -> SimpleNumericStatisticSpec:
        """Number of successful, non-null numeric scores."""
        return SimpleNumericStatisticSpec(kind="count", goal=goal)

    @staticmethod
    def percentile(p: float, *, goal: GoalSpec | None = None) -> PercentileStatisticSpec:
        """The ``p``-th percentile (``0 <= p <= 100``), computed with the type-7 algorithm."""
        return PercentileStatisticSpec(percentile=p, goal=goal)

    @staticmethod
    def precision(
        *,
        positive_label: str | None = None,
        average: AverageMethod | None = None,
        expected_key: str = "expected",
        labels: list[str] | None = None,
        goal: GoalSpec | None = None,
    ) -> ClassificationStatisticSpec:
        """Precision (positive predictive value) over ``(expected, predicted)`` label pairs.

        Pass ``positive_label`` for a binary metric or ``average`` for a multi-class one (exactly one).
        """
        return ClassificationStatisticSpec(
            kind="precision",
            positive_label=positive_label,
            average=average,
            expected_key=expected_key,
            labels=labels,
            goal=goal,
        )

    @staticmethod
    def recall(
        *,
        positive_label: str | None = None,
        average: AverageMethod | None = None,
        expected_key: str = "expected",
        labels: list[str] | None = None,
        goal: GoalSpec | None = None,
    ) -> ClassificationStatisticSpec:
        """Recall (true positive rate) over ``(expected, predicted)`` label pairs.

        Pass ``positive_label`` for a binary metric or ``average`` for a multi-class one (exactly one).
        """
        return ClassificationStatisticSpec(
            kind="recall",
            positive_label=positive_label,
            average=average,
            expected_key=expected_key,
            labels=labels,
            goal=goal,
        )

    @staticmethod
    def f1(
        *,
        positive_label: str | None = None,
        average: AverageMethod | None = None,
        expected_key: str = "expected",
        labels: list[str] | None = None,
        goal: GoalSpec | None = None,
    ) -> ClassificationStatisticSpec:
        """F1 score (harmonic mean of precision and recall) over ``(expected, predicted)`` pairs.

        Pass ``positive_label`` for a binary metric or ``average`` for a multi-class one (exactly one).
        """
        return ClassificationStatisticSpec(
            kind="f1",
            positive_label=positive_label,
            average=average,
            expected_key=expected_key,
            labels=labels,
            goal=goal,
        )

    @staticmethod
    def pass_at(k: int | None = None, *, threshold: float, goal: GoalSpec | None = None) -> PassStatisticSpec:
        """pass@k: probability that at least one of ``k`` generations of a record passes.

        A generation passes when the mean of its successful scores is ``>= threshold`` (a single
        score when the evaluator scores each generation once). Per record, with ``n`` generations
        that have a successful score and ``c`` passing generations, the unbiased estimator is
        ``1 - C(n-c, k)/C(n, k)``; the statistic is the mean over the records with ``n >= k``
        (records with fewer such generations, e.g. after an errored generation when
        ``k = num_generations``, are excluded). ``k=None`` means the run's
        ``num_generations``. Id: ``pass_at_{k}``.
        """
        return PassStatisticSpec(kind="pass_at", k=k, threshold=threshold, goal=goal)

    @staticmethod
    def pass_k(k: int | None = None, *, threshold: float, goal: GoalSpec | None = None) -> PassStatisticSpec:
        """pass^k: probability that all ``k`` generations of a record pass.

        A generation passes when the mean of its successful scores is ``>= threshold`` (a single
        score when the evaluator scores each generation once). Per record, with ``n`` generations
        that have a successful score and ``c`` passing generations, the unbiased estimator is
        ``C(c, k)/C(n, k)``; the statistic is the mean over
        the records with ``n >= k``. With ``n = k`` this is "all passed" (and pass@k is "any
        passed"). ``k=None`` means the run's ``num_generations``. Id: ``pass_k_{k}``.
        """
        return PassStatisticSpec(kind="pass_k", k=k, threshold=threshold, goal=goal)


# The historical default statistics for numeric scores, in their stable display order. Used when an
# evaluator omits ``statistics`` (backward compatibility). ``avg`` is the headline (first) entry.
DEFAULT_NUMERIC_STATISTIC_KINDS: tuple[NumericStatisticKind, ...] = ("avg", "min", "max", "std", "count")


def default_numeric_statistics() -> list[SimpleNumericStatisticSpec]:
    """The historical numeric default statistic set (avg, min, max, std, count), goal-free."""
    return [SimpleNumericStatisticSpec(kind=kind) for kind in DEFAULT_NUMERIC_STATISTIC_KINDS]
