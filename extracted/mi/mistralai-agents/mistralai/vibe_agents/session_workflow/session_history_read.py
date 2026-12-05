"""The history a revived run of a Session opens with, read from the Agents API.

When the Agents API starts a root vibe.code Session's Workflow again under the same Session id, the
new run has no Runtime state to restore. Its worker reads the Session's stored history once and opens
its Harness Session from the answer: ``messages`` seed the model conversation, and
``continuation_entries`` go to ``SessionContinuation.from_history``.
"""

from typing import Final
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, JsonValue

from mistralai.vibe.harness.core import protocol as core_protocol
from mistralai.vibe.harness.session_values import EXPERIMENTAL
from mistralai.vibe_agents._internal.wire_models import ForwardCompatibleModel
from mistralai.vibe_agents.session_workflow.commands import JsonObject

READ_SESSION_HISTORY_PROCEDURE: Final = "read_session_history"


class ReadSessionHistoryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID
    """The calling root Session, which is its own Workflow id."""


class ContinuationEntry(BaseModel):
    """A stored history entry, as ``SessionContinuation.from_history`` reads it."""

    model_config = ConfigDict(extra="ignore")

    annotations: dict[str, JsonValue] = Field(default_factory=dict)


class SessionHistoryChannels(ForwardCompatibleModel):
    """What the controller stores of a Session's channels, given back to a revived run by ``read_session_history``.

    Its own inbounds and outbounds are JSON the run reads one by one, so one it cannot read gives a notice instead of
    failing the revival.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    inbounds: list[JsonObject] = Field(default_factory=list)
    """The worker forms of the Session's own live inbounds, as ``put_session_inbounds`` entries carried them."""
    outbounds: list[JsonObject] = Field(default_factory=list)
    """The worker forms of the Session's outbounds the agent does not declare, as the last accepted
    ``put_session_outbounds`` carried them."""
    declared_outbound_ids: list[str] | None = None
    """The agent's declared outbounds the Session still holds, as the last accepted ``put_session_outbounds`` carried
    them. None: every outbound the agent declares, in the revived run's build, so after a redeploy the Session holds
    the new build's declared outbounds."""
    origin: JsonObject | None = None
    """The origin destination, as the last accepted ``put_session_outbounds`` carried it."""


def no_history_channels(channels: SessionHistoryChannels | None) -> bool:
    """Whether ``read_session_history`` has nothing to give back of the Session's channels."""
    return channels is None or channels == SessionHistoryChannels()


class ReadSessionHistoryResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    messages: list[core_protocol.Message] = Field(default_factory=list)
    """The model conversation, oldest first, for the Harness Host's ``initial_history``."""
    continuation_entries: list[ContinuationEntry] = Field(default_factory=list)
    """The notices the Session already showed, as one ``shown_notices`` snapshot entry, or none when
    it showed none."""
    dropped_entry_count: int = 0
    """How many stored conversation entries the size cap left out of ``messages``; 0 when the
    whole replayed view fits."""
    channels: SessionHistoryChannels | None = Field(
        default=None, exclude_if=no_history_channels, json_schema_extra=EXPERIMENTAL
    )
    """What the controller stores of the Session's channels: its own inbounds and outbounds and its origin destination.
    Left out when there is none, so every other answer keeps its payload; a Worker that predates it ignores it."""


__all__ = [
    "READ_SESSION_HISTORY_PROCEDURE",
    "ContinuationEntry",
    "ReadSessionHistoryRequest",
    "ReadSessionHistoryResult",
    "SessionHistoryChannels",
    "no_history_channels",
]
