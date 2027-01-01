"""A metric's words: its kind, which way is better, how its points fold, and where a run's number came from."""

from __future__ import annotations

from ...compat import StrEnum


class MetricKind(StrEnum):
    """The label a metric is logged under. These are the ones Probe names; a run logs any other it likes."""

    MODEL = "model"  # what a person's own code logs, and the label of a point sent without one
    HARDWARE = "hardware"  # a machine reading: Probe's own (`hw/`), a rollout's, or W&B's system metrics
    SYSTEM = "system"  # an ordinary label some scripts send; says nothing about a machine


#: How the name of a reading Probe takes of a machine starts, all sent as `hardware`. It tells them from a rollout's
#: (`rollout/gpu/*`); a script may use it too, so it never says by itself that a metric is hardware.
HARDWARE_KEY_PREFIX = "hw/"


def is_hardware_kind(kind: str | None) -> bool:
    """Is this metric hardware? Its label alone says so, never its name."""
    return kind == MetricKind.HARDWARE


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
