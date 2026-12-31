"""MetricPoint: one recorded value of one metric key on a run, at a step and coordinate."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar, Literal
from uuid import UUID

from pydantic import AliasChoices, Field

from ..field_facts import Column, FieldFacts, Unit, ValueType, Worked
from ..records import Record

#: What a stored non-finite value was: the wire carries `value: null` plus this marker.
MetricNonFinite = Literal["nan", "inf", "-inf"]


class MetricPoint(Record):
    """A metric point as every surface reads it."""

    #: In ClickHouse; the curve it belongs to is a `Metric`.
    table: ClassVar[str] = "metric_points"

    id: Annotated[int, FieldFacts("ID", ValueType.TEXT, is_public=True, public_cut="app.runs.telemetry.metric_store.variant_order:KeyedOrder.hide_id")]
    run_id: Annotated[UUID, FieldFacts("Run", ValueType.LINK, is_public=True)]
    step_index: Annotated[int | None, FieldFacts("Step", ValueType.NUMBER, unit=Unit.STEP, is_public=True, home=Worked("app.runs.telemetry.metric_store.backends.clickhouse.rows:make_scoped_points_sql"))] = None
    kind: Annotated[str, FieldFacts("Kind", ValueType.CHOICE, is_public=True)]
    key: Annotated[str, FieldFacts("Metric", ValueType.NAME, is_public=True)]
    # None exactly when `nonfinite` names the stored NaN / +inf / -inf.
    value: Annotated[float | None, FieldFacts("Value", ValueType.NUMBER, is_public=True)]
    nonfinite: Annotated[MetricNonFinite | None, FieldFacts("Not a number", ValueType.CHOICE, is_public=True, home=Column("value"))] = None
    wall_clock: Annotated[datetime, FieldFacts("Captured", ValueType.TIME, is_public=True)]
    dimensions: Annotated[dict, FieldFacts("Dimensions", ValueType.MAP, is_public=True, public_cut="app.accounts.sharing.public.machines.machines:MachineNames.hide_dimensions")] = Field(default_factory=dict)
    labels: Annotated[dict, FieldFacts("Labels", ValueType.MAP, is_public=True, public_cut="app.accounts.sharing.public.machines.machines:MachineNames.hide_dimensions")] = Field(default_factory=dict)
    timeline_event_id: Annotated[UUID | None, FieldFacts("Timeline event", ValueType.LINK, is_public=True, home=Column("span_id"))] = Field(None, validation_alias=AliasChoices("timeline_event_id", "span_id"))
