"""TimelineImport: one request of an agent's raw events (`POST /v1/runs/{run}/timeline/import`), the
model the server and the client checker both validate with."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from ..records.timeline_event.status import TimelineImportSource
from ..units import BYTES_PER_MIB

#: The call client protocol version a client names in its `Probe-Client` header.
TIMELINE_IMPORT_PROTOCOL_VERSION = 1
#: `<language>/<protocol version>`, e.g. `typescript/1`: lets the server count refusals per client.
PROBE_CLIENT_HEADER = "Probe-Client"
#: A well-formed `Probe-Client` value, lowercased (`fullmatch`): the server's label, the checker's rule.
PROBE_CLIENT_PATTERN = r"[a-z][a-z0-9_.+-]{0,31}/[0-9]{1,4}"
#: Raw events per request; past it the server answers 413 and the client splits parent-first.
MAX_IMPORT_EVENTS_PER_REQUEST = 1_000
#: Request body bytes; past it the server answers 413 and the client splits parent-first.
MAX_IMPORT_BODY_BYTES = 4 * BYTES_PER_MIB
#: The rollout attribute naming the source that wrote a rollout; such rollouts get no LLM description.
IMPORT_SOURCE_ATTRIBUTE = "import_source"


class TimelineImport(BaseModel):
    """Raw events of one or more calls. Each agent call becomes one trial."""

    source: TimelineImportSource
    #: The framework's own version (e.g. `@mastra/core` 1.81.0), kept on the trial.
    source_version: str | None = Field(default=None, max_length=64)
    #: Events as the source emits them; each source validates its own shape.
    timeline_events: list[dict[str, Any]]


class TimelineImportResult(BaseModel):
    #: Events written to the run's event tree (raw events the tree does not keep are not counted).
    upserted: int
    #: The rollout event ids this batch wrote to, one per call.
    rollout_event_ids: list[UUID]
