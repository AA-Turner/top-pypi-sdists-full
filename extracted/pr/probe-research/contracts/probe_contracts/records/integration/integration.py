"""Integration: an outside tool a team linked to Probe, and what came from it."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..field_facts import Column, FieldFacts, ValueType, Worked
from ..records import Record
from .vocabulary import MirrorSource


class Integration(Record):
    """A link to an outside tool. What it brought in is `mirrored_objects`; GitHub, AWS and GCP keep their own tables."""

    table: ClassVar[str] = "mirror_connections"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    source: Annotated[MirrorSource, FieldFacts("Tool", ValueType.CHOICE)]
    status: Annotated[str, FieldFacts("State", ValueType.STATUS)]
    name: Annotated[str | None, FieldFacts("Name", ValueType.NAME)] = None
    scope: Annotated[list[dict], FieldFacts("Covers", ValueType.BLOCK, is_list=True)] = Field(default_factory=list)
    target_workspace_id: Annotated[UUID | None, FieldFacts("Files into", ValueType.LINK)] = None
    sync_enabled: Annotated[bool, FieldFacts("Syncing", ValueType.YES_NO)] = True
    last_sync_at: Annotated[datetime | None, FieldFacts("Last synced", ValueType.TIME)] = None
    last_attempt_at: Annotated[datetime | None, FieldFacts("Last attempt", ValueType.TIME)] = None
    last_error: Annotated[str | None, FieldFacts("Last error", ValueType.TEXT)] = None
    key_first_eight: Annotated[str | None, FieldFacts("Key starts with", ValueType.TEXT)] = None
    key_last_four: Annotated[str | None, FieldFacts("Key ends with", ValueType.TEXT)] = None
    counts: Annotated[dict | None, FieldFacts("Imported", ValueType.COUNT, home=Worked("app.integrations.mirror.store:counts_by_kind"))] = None
    source_state: Annotated[str | None, FieldFacts("State in the tool", ValueType.CHOICE, home=Column("source_state", table="mirrored_objects"))] = None
    source_url: Annotated[str | None, FieldFacts("Link in the tool", ValueType.LINK, home=Column("source_url", table="mirrored_objects"))] = None
    created_by: Annotated[UUID | None, FieldFacts("Created by", ValueType.PERSON)] = None
    created_at: Annotated[datetime, FieldFacts("Added", ValueType.TIME)]
    updated_at: Annotated[datetime, FieldFacts("Updated", ValueType.TIME)]
