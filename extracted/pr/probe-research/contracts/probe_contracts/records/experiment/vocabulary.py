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


class FieldSource(StrEnum):
    """Who composed the text now in the row, as stored: `lane` (Probe composed it), `agent` or `human`.

    A client never sends `lane`; what it sends as `composed` is stored as `lane`.
    """

    # The STORED vocabulary; Mirrors `entity_overviews.source`, deliberately.

    #: Probe composed it: the petname, or a library default (`Authorship.COMPOSED`).
    LANE = "lane"
    #: An agent chose it (see `Authorship.AGENT`).
    AGENT = "agent"
    #: A person composed it. Terminal.
    HUMAN = "human"
