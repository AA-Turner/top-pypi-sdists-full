"""Message: something a person, an agent or Probe said, in a thread or to a coding agent's session."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..field_facts import Column, FieldFacts, ValueType, Worked
from ..records import Record
from .vocabulary import MessageDecision, MessageState, SenderKind


class Message(Record):
    """A message, in a thread or to a session: one shape for sending, storing and reading both."""

    table: ClassVar[str] = "agent_session_messages"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    thread_id: Annotated[UUID | None, FieldFacts("Thread", ValueType.LINK, home=Column("thread_id", table="thread_events"))] = None
    session_id: Annotated[str | None, FieldFacts("To", ValueType.LINK)] = None
    sender_user_id: Annotated[UUID, FieldFacts("From", ValueType.PERSON)]
    sender: Annotated[SenderKind, FieldFacts("Sent by", ValueType.CHOICE, home=Worked("app.capture.sessions.inbox.senders:sender_kind"))]
    sender_session_id: Annotated[str | None, FieldFacts("From session", ValueType.LINK)] = None
    body: Annotated[str, FieldFacts("Text", ValueType.TEXT, home=Worked("app.capture.sessions.thread_messages:get_message_body"))]
    links: Annotated[list[UUID], FieldFacts("Evidence", ValueType.LINK, is_list=True, home=Column("link_ids", table="thread_events"))] = Field(default_factory=list)
    about: Annotated[str | None, FieldFacts("About", ValueType.LINK)] = None
    state: Annotated[MessageState | None, FieldFacts("State", ValueType.STATUS, home=Worked("app.capture.sessions.messages:message_state"))] = None
    created_at: Annotated[datetime, FieldFacts("Sent", ValueType.TIME)]
    acked_at: Annotated[datetime | None, FieldFacts("Received", ValueType.TIME)] = None
    delivered_to_agent_at: Annotated[datetime | None, FieldFacts("Read", ValueType.TIME)] = None
    # Its chat was off but still open: it waits `check_in.KEPT_MESSAGE_WAIT_SECONDS`.
    kept_while_off: Annotated[bool, FieldFacts("Kept while off", ValueType.YES_NO)] = False
    answer: Annotated[MessageDecision | None, FieldFacts("Answer", ValueType.CHOICE)] = None
    answer_reason: Annotated[str | None, FieldFacts("Why", ValueType.TEXT)] = None
    answer_run_ids: Annotated[list[UUID], FieldFacts("Runs in the answer", ValueType.LINK, is_list=True)] = Field(default_factory=list)
    answered_at: Annotated[datetime | None, FieldFacts("Answered", ValueType.TIME)] = None
    supervisor_user_id: Annotated[UUID | None, FieldFacts("Supervisor", ValueType.PERSON)] = None
    # The staff message (`ClientMessage.message_id`) this is one person's copy of. Only `SenderKind.PROBE` has one.
    notice_id: Annotated[str | None, FieldFacts("Probe message", ValueType.TEXT)] = None
    # No agent may be shown it any more: another chat got the message, or it ended.
    closed_at: Annotated[datetime | None, FieldFacts("Taken back", ValueType.TIME)] = None
