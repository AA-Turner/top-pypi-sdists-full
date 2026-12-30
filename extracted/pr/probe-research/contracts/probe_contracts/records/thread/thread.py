"""Thread: a question, problem or idea a project is working through."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ...threads import ThreadKind, ThreadStatus
from ..field_facts import Column, FieldFacts, ValueType
from ..records import Record


class Thread(Record):
    """A research thread. The words its fields use are in `probe_contracts.threads`."""

    table: ClassVar[str] = "research_threads"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    project_id: Annotated[UUID, FieldFacts("Project", ValueType.LINK)]
    number: Annotated[int, FieldFacts("Number", ValueType.NUMBER)]
    version: Annotated[int, FieldFacts("Version", ValueType.NUMBER)]
    title: Annotated[str, FieldFacts("Name", ValueType.NAME)]
    kind: Annotated[ThreadKind, FieldFacts("Kind", ValueType.CHOICE)]
    status: Annotated[ThreadStatus, FieldFacts("Status", ValueType.STATUS)]
    description: Annotated[str, FieldFacts("Description", ValueType.TEXT)]
    context: Annotated[str, FieldFacts("Context", ValueType.TEXT)] = ""
    result: Annotated[str, FieldFacts("Result", ValueType.TEXT)] = ""
    position: Annotated[float | None, FieldFacts("Position", ValueType.NUMBER)] = None
    links: Annotated[list[dict], FieldFacts("Evidence", ValueType.LINK, is_list=True, home=Column("target_id", table="research_thread_links"))] = Field(default_factory=list)
    created_by_user_id: Annotated[UUID | None, FieldFacts("Created by", ValueType.PERSON)] = None
    surface: Annotated[str | None, FieldFacts("Written from", ValueType.CHOICE)] = None
    agent: Annotated[str | None, FieldFacts("Agent", ValueType.CHOICE)] = None
    origin_session_id: Annotated[str | None, FieldFacts("Session", ValueType.LINK)] = None
    created_at: Annotated[datetime, FieldFacts("Created", ValueType.TIME)]
    updated_at: Annotated[datetime, FieldFacts("Updated", ValueType.TIME)]
    resolved_at: Annotated[datetime | None, FieldFacts("Resolved", ValueType.TIME)] = None
    deleted_at: Annotated[datetime | None, FieldFacts("Deleted", ValueType.TIME)] = None
