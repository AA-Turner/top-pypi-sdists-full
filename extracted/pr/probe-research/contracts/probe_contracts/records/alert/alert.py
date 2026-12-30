"""Alert: one thing that happened to a run, a machine, a session, a project or the team, as every reader sees it."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..field_facts import OPEN_FIELD, FieldFacts, ValueType
from ..records import Record


class Alert(Record):
    """What happened and to what. Its queue, its keys and who was told stay in the server."""

    table: ClassVar[str] = "alerts"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    # Plain text on purpose: a server ahead of its reader may name a kind the reader does not know yet.
    kind: Annotated[str, FieldFacts("What happened", ValueType.CHOICE)]
    # info, warn or alert.
    severity: Annotated[str, FieldFacts("Severity", ValueType.CHOICE)]
    # What it is about: run, node, session, project or team, and its id.
    subject_kind: Annotated[str, FieldFacts("About a", ValueType.CHOICE)]
    subject_id: Annotated[str, FieldFacts("About", ValueType.LINK)]
    # A machine's alert names no run.
    run_id: Annotated[UUID | None, FieldFacts("Run", ValueType.LINK)] = None
    node_id: Annotated[UUID | None, FieldFacts("Machine", ValueType.LINK)] = None
    session_id: Annotated[str | None, FieldFacts("Session", ValueType.LINK)] = None
    cause: Annotated[str | None, FieldFacts("Cause", ValueType.CHOICE)] = None
    started_at: Annotated[datetime, FieldFacts("Started", ValueType.TIME)]
    # None: still going on.
    resolved_at: Annotated[datetime | None, FieldFacts("Ended", ValueType.TIME)] = None
    metadata: Annotated[dict, OPEN_FIELD] = Field(default_factory=dict)
