"""TraceBatch: one request of an agent's raw trace events (`POST /v1/runs/{run}/timeline/import`), the
model the server and the client checker both validate with."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from ..compat import StrEnum
from ..units import BYTES_PER_MIB

#: The trace client protocol version a client names in its `Probe-Client` header.
TRACE_PROTOCOL_VERSION = 1
#: `<language>/<protocol version>`, e.g. `typescript/1`: lets the server count refusals per client.
PROBE_CLIENT_HEADER = "Probe-Client"
#: A well-formed `Probe-Client` value, lowercased (`fullmatch`): the server's label, the checker's rule.
PROBE_CLIENT_PATTERN = r"[a-z][a-z0-9_.+-]{0,31}/[0-9]{1,4}"
#: Raw events per request; past it the server answers 413 and the client splits parent-first.
MAX_TRACE_EVENTS_PER_REQUEST = 1_000
#: Request body bytes; past it the server answers 413 and the client splits parent-first.
MAX_TRACE_BODY_BYTES = 4 * BYTES_PER_MIB
#: The rollout attribute naming the source that wrote a rollout; such rollouts get no LLM description.
TRACE_SOURCE_ATTRIBUTE = "trace_source"


class TraceSourceName(StrEnum):
    """The framework whose raw events a batch carries."""

    #: Mastra's exported spans (`@mastra/observability`), sent as the exporter receives them.
    MASTRA = "mastra"
    #: Events already shaped as rollout / turn / tool_call (`GenericTimelineEvent`).
    GENERIC = "generic"


class TraceEventType(StrEnum):
    """The event tree a rollout view draws: a rollout holds turns, a turn holds tool calls."""

    ROLLOUT = "rollout"
    TURN = "turn"
    TOOL_CALL = "tool_call"


class TraceEventStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class TraceBatch(BaseModel):
    """Raw events of one or more traces. A trace is one agent call and becomes one trial."""

    source: TraceSourceName
    #: The framework's own version (e.g. `@mastra/core` 1.81.0), kept on the trial.
    source_version: str | None = Field(default=None, max_length=64)
    #: Events as the source emits them; each source validates its own shape.
    timeline_events: list[dict[str, Any]]


class TraceBatchResult(BaseModel):
    #: Events written to the run's event tree (raw events the tree does not keep are not counted).
    upserted: int
    #: The rollout event ids this batch wrote to, one per trace.
    rollout_event_ids: list[UUID]
