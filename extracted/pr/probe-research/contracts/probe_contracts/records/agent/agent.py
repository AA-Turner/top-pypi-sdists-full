"""Agent: a standing agent of a team, what wakes it and what it may do."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..alert.vocabulary import AlertKind
from ..field_facts import Column, FieldFacts, Unit, ValueType
from ..records import Record
from .vocabulary import ActionKind, ActionStatus, Template


class Agent(Record):
    """An agent the team set up. What it did is in `agent_actions`."""

    table: ClassVar[str] = "agents"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    name: Annotated[str, FieldFacts("Name", ValueType.NAME)]
    template: Annotated[Template, FieldFacts("Kind", ValueType.CHOICE)]
    directive: Annotated[str, FieldFacts("Does", ValueType.TEXT)]
    alert_kinds: Annotated[list[AlertKind], FieldFacts("Listens to", ValueType.CHOICE, is_list=True)] = Field(default_factory=list)
    watch_user_ids: Annotated[list[UUID], FieldFacts("Applies to", ValueType.PERSON, is_list=True)] = Field(default_factory=list)
    watch_session_ids: Annotated[list[str], FieldFacts("Sessions it watches", ValueType.LINK, is_list=True)] = Field(default_factory=list)
    is_enabled: Annotated[bool, FieldFacts("On", ValueType.YES_NO)]
    is_dry_run: Annotated[bool, FieldFacts("Only suggests", ValueType.YES_NO)]
    schedule_minutes: Annotated[int | None, FieldFacts("When", ValueType.NUMBER, unit=Unit.MINUTE)] = None
    max_wakes_per_day: Annotated[int, FieldFacts("Daily limit", ValueType.COUNT)]
    max_steps: Annotated[int, FieldFacts("Steps a wake", ValueType.COUNT)]
    scopes: Annotated[list[ActionKind], FieldFacts("Can do", ValueType.ACCESS, is_list=True)] = Field(default_factory=list)
    last_scheduled_at: Annotated[datetime | None, FieldFacts("Last ran", ValueType.TIME)] = None
    last_action: Annotated[ActionStatus | None, FieldFacts("Last action", ValueType.STATUS, home=Column("status", table="agent_actions"))] = None
    last_action_reason: Annotated[str | None, FieldFacts("Why", ValueType.TEXT, home=Column("reason", table="agent_actions"))] = None
    created_by: Annotated[UUID | None, FieldFacts("Created by", ValueType.PERSON)] = None
    created_at: Annotated[datetime, FieldFacts("Created", ValueType.TIME)]
    updated_at: Annotated[datetime, FieldFacts("Updated", ValueType.TIME)]
