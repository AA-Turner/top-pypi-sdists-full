"""The raw event shape each import source accepts: `GenericTimelineEvent` and the Mastra fields read."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from ..records.timeline_event.kinds import ImportedEventType
from ..records.timeline_event.status import TimelineEventStatus

#: Longest call or event id a client may send (up to 128 characters).
MAX_IMPORT_ID_CHARS = 128
#: Longest event name kept; a longer one is clipped.
MAX_IMPORT_NAME_CHARS = 512


class GenericTimelineEvent(BaseModel):
    """An event a client already shaped as rollout / turn / tool_call. One rollout per call."""

    model_config = ConfigDict(extra="forbid")

    external_rollout_id: str = Field(min_length=1, max_length=MAX_IMPORT_ID_CHARS)
    timeline_event_id: str = Field(min_length=1, max_length=MAX_IMPORT_ID_CHARS)
    #: The parent's `timeline_event_id` in the same call; omitted on the rollout.
    parent_event_id: str | None = Field(default=None, max_length=MAX_IMPORT_ID_CHARS)
    event_type: ImportedEventType
    name: str | None = Field(default=None, max_length=MAX_IMPORT_NAME_CHARS)
    status: Literal[TimelineEventStatus.RUNNING, TimelineEventStatus.COMPLETED, TimelineEventStatus.FAILED] = (
        TimelineEventStatus.COMPLETED
    )
    started_at: datetime | None = None
    ended_at: datetime | None = None
    #: Turn: message, reasoning, prompt_tokens, completion_tokens. Tool call: function_name,
    #: arguments, result. Either: outcome (succeeded / failed).
    attributes: dict[str, Any] = Field(default_factory=dict)


class MastraEvent(BaseModel):
    """The fields of a Mastra exported event (`ExportedSpan`, `@mastra/core` 1.x) the server reads."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    timeline_event_id: str = Field(alias="id", min_length=1, max_length=MAX_IMPORT_ID_CHARS)
    external_rollout_id: str = Field(alias="traceId", min_length=1, max_length=MAX_IMPORT_ID_CHARS)
    parent_event_id: str | None = Field(
        default=None, alias="parentSpanId", max_length=MAX_IMPORT_ID_CHARS
    )
    #: `agent_run`, `model_step`, `model_chunk`, `tool_call`, ... (Mastra's `SpanType`).
    event_type: str = Field(alias="type")
    name: str | None = None
    entity_name: str | None = Field(default=None, alias="entityName")
    started_at: datetime | None = Field(default=None, alias="startTime")
    ended_at: datetime | None = Field(default=None, alias="endTime")
    input: Any = None
    output: Any = None
    attributes: dict[str, Any] | None = None
    error_info: dict[str, Any] | None = Field(default=None, alias="errorInfo")
    #: `success`, `error`, `abort`, ... (Mastra's `SPAN_OUTCOMES`) once the event ended.
    outcome: str | None = None
