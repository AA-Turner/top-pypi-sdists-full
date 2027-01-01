"""View: how a team arranged a page: what is pinned, how a chart is drawn, which view was saved."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ...pins import PinKind
from ..field_facts import Column, FieldFacts, ValueType
from ..records import Record


class View(Record):
    """One saved choice about a page: a chart's settings (`chart_settings`), a pin (`pins`) or a saved view of a run's charts (`metric_views`)."""

    table: ClassVar[str] = "chart_settings"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT, is_public=True)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    project_id: Annotated[UUID | None, FieldFacts("Project", ValueType.LINK, is_public=True)] = None
    experiment_id: Annotated[UUID | None, FieldFacts("Experiment", ValueType.LINK, is_public=True)] = None
    run_id: Annotated[UUID | None, FieldFacts("Run", ValueType.LINK, is_public=True)] = None
    metric_key: Annotated[str | None, FieldFacts("Metric", ValueType.LINK, is_public=True)] = None
    settings: Annotated[dict | None, FieldFacts("Chart settings", ValueType.BLOCK, is_public=True, public_cut="app.runs.telemetry.charts.public:sanitize_chart_setting_for_public")] = Field(default_factory=dict)
    # A direct pin, a project metric list, or a hidden inherited pane.
    is_pinned: Annotated[bool | None, FieldFacts("Pinned", ValueType.YES_NO, home=Column("is_pinned", table="pins"))] = None
    pane_id: Annotated[UUID | None, FieldFacts("Pane", ValueType.LINK, home=Column("pane_id", table="pins"))] = None
    kind: Annotated[PinKind | None, FieldFacts("Pinned kind", ValueType.CHOICE, is_public=True, home=Column("kind", table="pins"))] = None
    ref: Annotated[dict | None, FieldFacts("Pinned", ValueType.BLOCK, is_public=True, home=Column("ref", table="pins"))] = None
    ref_key: Annotated[
        str | None,
        FieldFacts("Pinned item", ValueType.LINK, is_public=True, home=Column("ref_key", table="pins")),
    ] = None
    position: Annotated[int | None, FieldFacts("Position", ValueType.NUMBER, is_public=True, home=Column("position", table="pins"))] = None
    # A saved view.
    name: Annotated[str | None, FieldFacts("Name", ValueType.NAME, is_public=True, home=Column("name", table="metric_views"))] = None
    spec: Annotated[dict | None, FieldFacts("Formula", ValueType.BLOCK, is_public=True, home=Column("spec", table="metric_views"))] = None
    created_by: Annotated[str | None, FieldFacts("Created by", ValueType.PERSON, home=Column("created_by", table="metric_views"))] = None
    created_at: Annotated[datetime | None, FieldFacts("Created", ValueType.TIME, is_public=True, home=Column("created_at", table="metric_views"))] = None
    updated_at: Annotated[datetime | None, FieldFacts("Updated", ValueType.TIME, is_public=True)] = None
