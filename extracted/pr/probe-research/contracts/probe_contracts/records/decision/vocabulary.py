"""Who made a decision, who wrote it down, and what it did to what."""

from __future__ import annotations

from ...compat import StrEnum


class DecisionActorKind(StrEnum):
    """Who made the call, as a decision is served and stored."""

    PERSON = "person"
    AGENT = "agent"


class DecisionWriter(StrEnum):
    """Who wrote the record, from the credential: the session's agent, or the Probe daemon's key."""

    AGENT = "agent"
    DAEMON = "daemon"


class DecisionEffect(StrEnum):
    STARTED = "started"
    STOPPED = "stopped"
    CHANGED = "changed"
    BASED_ON = "based_on"


class DecisionTargetType(StrEnum):
    EXPERIMENT = "experiment"
    RUN = "run"
