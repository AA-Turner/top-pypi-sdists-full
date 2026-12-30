"""A metric's words: which way is better, and where a run's number came from."""

from __future__ import annotations

from ...compat import StrEnum


class MetricGoal(StrEnum):
    """Which way is better. Declared, never read off a name."""

    MIN = "min"
    MAX = "max"


class ValueSource(StrEnum):
    """Where a run's number came from. Served beside it as `value_source`."""

    #: The points the run logged: its last one, or its best when the metric asks for that.
    LAST_LOGGED = "last_logged"
    #: The run logged no such series: what its script (or W&B) saved as the summary.
    SAVED = "saved"
