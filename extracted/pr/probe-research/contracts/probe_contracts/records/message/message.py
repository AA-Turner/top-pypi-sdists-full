"""Message: something a person, an agent or Probe told a coding agent's session."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..field_facts import FieldFacts, ValueType, Worked
from ..records import Record
from .vocabulary import MessageState, SenderKind


class Message(Record):
    """A message to a session."""

    table: ClassVar[str] = "session_messages"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    session_id: Annotated[str, FieldFacts("To", ValueType.LINK)]
    sender_user_id: Annotated[UUID, FieldFacts("From", ValueType.PERSON)]
    sender: Annotated[SenderKind, FieldFacts("Sent by", ValueType.CHOICE, home=Worked("app.capture.sessions.messages:sender_kind"))]
    sender_session_id: Annotated[str | None, FieldFacts("From session", ValueType.LINK)] = None
    body: Annotated[str, FieldFacts("Text", ValueType.TEXT)]
    about: Annotated[str | None, FieldFacts("About", ValueType.LINK)] = None
    state: Annotated[MessageState | None, FieldFacts("State", ValueType.STATUS, home=Worked("app.capture.sessions.messages:message_state"))] = None
    created_at: Annotated[datetime, FieldFacts("Sent", ValueType.TIME)]
    acked_at: Annotated[datetime | None, FieldFacts("Received", ValueType.TIME)] = None
    delivered_to_agent_at: Annotated[datetime | None, FieldFacts("Read", ValueType.TIME)] = None
    answer: Annotated[str | None, FieldFacts("Answer", ValueType.CHOICE)] = None
    answer_reason: Annotated[str | None, FieldFacts("Why", ValueType.TEXT)] = None
    answer_run_ids: Annotated[list[UUID], FieldFacts("Runs in the answer", ValueType.LINK, is_list=True)] = Field(default_factory=list)
    answered_at: Annotated[datetime | None, FieldFacts("Answered", ValueType.TIME)] = None
    supervisor_user_id: Annotated[UUID | None, FieldFacts("Supervisor", ValueType.PERSON)] = None
