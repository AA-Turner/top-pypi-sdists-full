"""Pane: a small live page an author pins to a project, an experiment or a run."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ...pane_api import PaneShowsOn, PaneWidth, PaneWriterKind
from ..field_facts import Column, FieldFacts, ValueType
from ..records import Record


class Pane(Record):
    """A pane. Its page is HTML that reads runs through the pane API (`probe_contracts.pane_api`)."""

    table: ClassVar[str] = "panes"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT, is_public=True)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    project_id: Annotated[UUID | None, FieldFacts("Project", ValueType.LINK, is_public=True)] = None
    experiment_id: Annotated[UUID | None, FieldFacts("Experiment", ValueType.LINK, is_public=True)] = None
    run_id: Annotated[UUID | None, FieldFacts("Run", ValueType.LINK, is_public=True)] = None
    slug: Annotated[str, FieldFacts("Address", ValueType.TEXT, is_public=True)]
    title: Annotated[str, FieldFacts("Name", ValueType.NAME, is_public=True)]
    html: Annotated[str, FieldFacts("Page", ValueType.TEXT, is_public=True)]
    recipe: Annotated[dict, FieldFacts("Recipe", ValueType.BLOCK, is_public=True, public_cut="app.accounts.sharing.public.reads.views.panes:cut_recipe")] = Field(default_factory=dict)
    color: Annotated[str | None, FieldFacts("Color", ValueType.CHOICE, is_public=True)] = None
    version: Annotated[int | None, FieldFacts("Version", ValueType.NUMBER, home=Column("version", table="pane_versions"))] = None
    position: Annotated[int, FieldFacts("Position", ValueType.NUMBER, is_public=True)]
    width: Annotated[PaneWidth, FieldFacts("Width", ValueType.CHOICE, is_public=True)]
    shows_on: Annotated[PaneShowsOn, FieldFacts("Shows on", ValueType.CHOICE, is_public=True)]
    created_by: Annotated[str | None, FieldFacts("Created by", ValueType.PERSON)] = None
    updated_by: Annotated[str | None, FieldFacts("Changed by", ValueType.PERSON)] = None
    updated_via: Annotated[PaneWriterKind, FieldFacts("Changed with", ValueType.CHOICE, is_public=True)]
    created_at: Annotated[datetime, FieldFacts("Created", ValueType.TIME, is_public=True)]
    updated_at: Annotated[datetime, FieldFacts("Updated", ValueType.TIME, is_public=True)]
