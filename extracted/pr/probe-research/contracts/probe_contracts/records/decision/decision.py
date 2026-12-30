"""Decision: a choice made in a project, why, and what it changed."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..field_facts import Column, FieldFacts, ValueType
from ..records import Record
from .vocabulary import DecisionActorKind, DecisionWriter


class Decision(Record):
    """A decision, as `/v1/projects/{scope}/decisions` serves it."""

    table: ClassVar[str] = "decisions"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    project_id: Annotated[UUID, FieldFacts("Project", ValueType.LINK)]
    experiment_id: Annotated[UUID | None, FieldFacts("Experiment", ValueType.LINK)] = None
    title: Annotated[str, FieldFacts("Name", ValueType.NAME)]
    detail: Annotated[str, FieldFacts("Why", ValueType.TEXT)]
    rejected: Annotated[str | None, FieldFacts("Not chosen", ValueType.TEXT)] = None
    decided_by_kind: Annotated[DecisionActorKind, FieldFacts("Decided by a", ValueType.CHOICE)]
    decided_by_user_id: Annotated[UUID | None, FieldFacts("Decided by", ValueType.PERSON)] = None
    decided_at: Annotated[datetime, FieldFacts("Decided", ValueType.TIME)]
    written_by: Annotated[DecisionWriter, FieldFacts("Written by", ValueType.CHOICE)]
    session_agent: Annotated[str | None, FieldFacts("Agent", ValueType.CHOICE)] = None
    session_id: Annotated[str | None, FieldFacts("Session", ValueType.LINK)] = None
    follows: Annotated[UUID | None, FieldFacts("Follows", ValueType.LINK)] = None
    also_follows: Annotated[list[UUID], FieldFacts("Also follows", ValueType.LINK, is_list=True)] = Field(default_factory=list)
    targets: Annotated[list[dict], FieldFacts("Affects", ValueType.LINK, is_list=True, home=Column("target_id", table="decision_targets"))] = Field(default_factory=list)
    evidence: Annotated[list[str], FieldFacts("Evidence", ValueType.LINK, is_list=True)] = Field(default_factory=list)
    imported: Annotated[bool, FieldFacts("Imported", ValueType.YES_NO)] = False
    created_at: Annotated[datetime, FieldFacts("Created", ValueType.TIME)]
