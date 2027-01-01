"""Alert: one thing that happened to a run, a machine, a session, a project or the team, as every reader sees it."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..field_facts import OPEN_FIELD, Column, FieldFacts, ValueType, Worked
from ..records import Record
from .vocabulary import AlertKind, SubjectKind

_WORDS = Worked("app.alerts.alert_rule:describe_alert")


class Alert(Record):
    """What happened, to what, and in which words. Its queue, its keys and who was told stay in the server."""

    table: ClassVar[str] = "alerts"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    # An answer keeps it plain text: a server ahead of its reader may name a kind the reader does not know yet.
    kind: Annotated[AlertKind, FieldFacts("What happened", ValueType.CHOICE)]
    # info, warn or alert.
    severity: Annotated[str, FieldFacts("Severity", ValueType.CHOICE)]
    # What it is about, and its id.
    subject_kind: Annotated[SubjectKind, FieldFacts("About a", ValueType.CHOICE)]
    subject_id: Annotated[str, FieldFacts("About", ValueType.LINK)]
    # A machine's alert names no run.
    run_id: Annotated[UUID | None, FieldFacts("Run", ValueType.LINK)] = None
    machine_id: Annotated[UUID | None, FieldFacts("Machine", ValueType.LINK)] = None
    session_id: Annotated[str | None, FieldFacts("Session", ValueType.LINK)] = None
    # Its words, the same in an email, an agent's message and an answer of the API: what happened, what is known of it, what to do.
    name: Annotated[str | None, FieldFacts("Name", ValueType.NAME, home=_WORDS)] = None
    sentence: Annotated[str | None, FieldFacts("Details", ValueType.TEXT, home=_WORDS)] = None
    step: Annotated[str | None, FieldFacts("What to do", ValueType.TEXT, home=_WORDS)] = None
    # All of it in one line, as an agent was told it, and when.
    text: Annotated[str | None, FieldFacts("Message", ValueType.TEXT, home=Column("text", table="alert_deliveries"))] = None
    created_at: Annotated[datetime | None, FieldFacts("Told", ValueType.TIME, home=Column("created_at", table="alert_deliveries"))] = None
    cause: Annotated[str | None, FieldFacts("Cause", ValueType.CHOICE)] = None
    started_at: Annotated[datetime, FieldFacts("Started", ValueType.TIME)]
    # None: still going on.
    resolved_at: Annotated[datetime | None, FieldFacts("Ended", ValueType.TIME)] = None
    metadata: Annotated[dict, OPEN_FIELD] = Field(default_factory=dict)
