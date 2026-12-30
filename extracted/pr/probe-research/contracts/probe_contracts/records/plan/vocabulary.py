"""A plan's states, and what ties a record to one of its stages."""

from __future__ import annotations

from ...compat import StrEnum


class PlanState(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"


class PlanStatusSource(StrEnum):
    """`update`: the latest update with a status set it. `derived`: worked out from the records."""

    UPDATE = "update"
    DERIVED = "derived"


class PlanRecordKind(StrEnum):
    EXPERIMENT = "experiment"
    RUN = "run"


class PlanLinkRole(StrEnum):
    """`assigned`: the record's one stage in this project (an experiment's is its runs' default).
    `evidence`: a citation that never moves the record."""

    ASSIGNED = "assigned"
    EVIDENCE = "evidence"
