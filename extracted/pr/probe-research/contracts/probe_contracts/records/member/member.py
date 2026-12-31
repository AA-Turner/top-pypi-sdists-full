"""Member: a person in a team, and what they may do in it."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from ..field_facts import Column, FieldFacts, ValueType
from ..records import Record
from .vocabulary import TeamRole


class Member(Record):
    """A person's place in a team. Name, email and picture are the person's own (`users`)."""

    table: ClassVar[str] = "team_members"

    user_id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    role: Annotated[TeamRole, FieldFacts("Role", ValueType.CHOICE)]
    name: Annotated[str | None, FieldFacts("Name", ValueType.NAME, home=Column("name", table="users"))] = None
    email: Annotated[str | None, FieldFacts("Email", ValueType.TEXT, home=Column("email", table="users"))] = None
    picture: Annotated[str | None, FieldFacts("Picture", ValueType.LINK, home=Column("picture", table="users"))] = None
    created_at: Annotated[datetime, FieldFacts("Joined", ValueType.TIME)]
    last_seen_at: Annotated[datetime | None, FieldFacts("Last seen", ValueType.TIME, home=Column("last_seen_at", table="users"))] = None
    time_zone: Annotated[str | None, FieldFacts("Time zone", ValueType.TEXT, home=Column("time_zone", table="users"))] = None
    digest_email_enabled: Annotated[bool | None, FieldFacts("Digest emails", ValueType.YES_NO, home=Column("digest_email_enabled", table="users"))] = None
    crash_email_enabled: Annotated[bool | None, FieldFacts("Crash emails", ValueType.YES_NO, home=Column("crash_email_enabled", table="users"))] = None
