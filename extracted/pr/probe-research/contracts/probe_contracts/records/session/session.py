"""Session: one conversation with a coding agent, and what it worked on."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..field_facts import Column, FieldFacts, Unit, ValueType, Worked
from ..records import Record


class Session(Record):
    """A coding agent's session. Its text is a transcript, stored apart."""

    table: ClassVar[str] = "agent_session_activity"

    session_id: Annotated[str, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    agent: Annotated[str, FieldFacts("Agent", ValueType.CHOICE)]
    # The agent's own title, else the agent and its start.
    name: Annotated[str | None, FieldFacts("Name", ValueType.NAME, home=Worked("app.capture.sessions.views.session_naming:session_name"))] = None
    title: Annotated[str | None, FieldFacts("Title", ValueType.NAME)] = None
    owner_user_id: Annotated[UUID | None, FieldFacts("Researcher", ValueType.PERSON)] = None
    device_id: Annotated[str | None, FieldFacts("Machine", ValueType.LINK)] = None
    switch_state: Annotated[str | None, FieldFacts("Recording", ValueType.CHOICE)] = None
    switch_control: Annotated[str | None, FieldFacts("Recording set to", ValueType.CHOICE)] = None
    switch_by: Annotated[str | None, FieldFacts("Recording set by", ValueType.CHOICE)] = None
    first_seen_at: Annotated[datetime, FieldFacts("Started", ValueType.TIME)]
    last_seen_at: Annotated[datetime, FieldFacts("Updated", ValueType.TIME)]
    ended_at: Annotated[datetime | None, FieldFacts("Ended", ValueType.TIME)] = None
    digest: Annotated[dict | None, FieldFacts("Digest", ValueType.BLOCK, home=Column("digest", table="session_digests"))] = None
    summary: Annotated[str | None, FieldFacts("Summary", ValueType.TEXT, home=Worked("app.capture.sessions.listing.listing:get_summary_line"))] = None
    # What its model calls used, live and folded ones together.
    input_tokens: Annotated[int | None, FieldFacts("Input tokens", ValueType.COUNT, unit=Unit.TOKEN, home=Worked("app.capture.sessions.effort:make_session_tokens_sql"))] = None
    output_tokens: Annotated[int | None, FieldFacts("Output tokens", ValueType.COUNT, unit=Unit.TOKEN, home=Worked("app.capture.sessions.effort:make_session_tokens_sql"))] = None
    cache_read_tokens: Annotated[int | None, FieldFacts("Cache read tokens", ValueType.COUNT, unit=Unit.TOKEN, home=Worked("app.capture.sessions.effort:make_session_tokens_sql"))] = None
    cache_write_tokens: Annotated[int | None, FieldFacts("Cache write tokens", ValueType.COUNT, unit=Unit.TOKEN, home=Worked("app.capture.sessions.effort:make_session_tokens_sql"))] = None
    work: Annotated[list[dict], FieldFacts("Worked on", ValueType.LINK, is_list=True, home=Column("entity_id", table="session_links"))] = Field(default_factory=list)
    redaction_count: Annotated[int, FieldFacts("Secrets removed", ValueType.COUNT)] = 0
    redaction_rules: Annotated[list[str], FieldFacts("Kinds of secret removed", ValueType.TEXT, is_list=True)] = Field(default_factory=list)
