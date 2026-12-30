"""What came of an experiment."""

from __future__ import annotations

from ...compat import StrEnum


class ExperimentOutcome(StrEnum):
    #: The approach was abandoned or did not pan out.
    DEAD_END = "dead_end"


class ParentVia(StrEnum):
    """How we know which experiment another one came from."""

    #: Someone recorded a link between the two experiments.
    RECORDED = "recorded"
    #: No such link: this experiment's runs came from the other's.
    RUNS = "runs"
