"""A metric's words: which way is better, how its points fold, and where a run's number came from."""

from __future__ import annotations

from ...compat import StrEnum


class MetricGoal(StrEnum):
    """Which way is better. Declared, never read off a name."""

    MIN = "min"
    MAX = "max"


class MetricAgg(StrEnum):
    """How a key's series folds (`run.log`'s `agg`); the first declaration per run and key is kept."""

    MEAN = "mean"  # the weighted mean: sum(value x weight) / sum(weight)
    SUM = "sum"  # sum(value x weight)
    MIN = "min"
    MAX = "max"
    COUNT = "count"


class ValueSource(StrEnum):
    """Where a run's number came from. Served beside it as `value_source`."""

    #: The points the run logged: its last one, or its best when the metric asks for that.
    LAST_LOGGED = "last_logged"
    #: The run logged no such series: what its script (or W&B) saved as the summary.
    SAVED = "saved"
