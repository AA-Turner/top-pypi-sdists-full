"""Plan: a project's plan file as last saved, its stages and what proves each."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..field_facts import Column, FieldFacts, ValueType
from ..records import Record
from .vocabulary import PlanState


class Plan(Record):
    """A project's plan. Its stages are `plan_stages`; their words are in `stages.py`."""

    table: ClassVar[str] = "plans"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    project_id: Annotated[UUID, FieldFacts("Project", ValueType.LINK)]
    state: Annotated[PlanState, FieldFacts("State", ValueType.STATUS)]
    revision: Annotated[int, FieldFacts("Revision", ValueType.NUMBER)]
    body: Annotated[str | None, FieldFacts("Text", ValueType.TEXT)] = None
    approved_at: Annotated[datetime | None, FieldFacts("Approved", ValueType.TIME)] = None
    approved_revision: Annotated[int | None, FieldFacts("Approved version", ValueType.NUMBER)] = None
    source_path: Annotated[str, FieldFacts("From file", ValueType.LINK)]
    source_sha256: Annotated[str, FieldFacts("File fingerprint", ValueType.TEXT)]
    source_repo: Annotated[str | None, FieldFacts("Code", ValueType.LINK)] = None
    source_commit: Annotated[str | None, FieldFacts("Commit", ValueType.TEXT)] = None
    stages: Annotated[list[dict], FieldFacts("Stages", ValueType.LINK, is_list=True, home=Column("title", table="plan_stages"))] = Field(default_factory=list)
    criterion: Annotated[str | None, FieldFacts("Done when", ValueType.TEXT, home=Column("criterion", table="plan_stages"))] = None
    records: Annotated[list[dict], FieldFacts("Proof", ValueType.LINK, is_list=True, home=Column("record_id", table="plan_stage_links"))] = Field(default_factory=list)
    created_at: Annotated[datetime, FieldFacts("Created", ValueType.TIME)]
    updated_at: Annotated[datetime, FieldFacts("Updated", ValueType.TIME)]
