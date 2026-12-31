"""Metric: one curve of a run: a key, its labels, and the facts kept about its points."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import AliasChoices, Field

from ..field_facts import Column, FieldFacts, Key, Unit, ValueType
from ..records import Record
from .vocabulary import MetricGoal


class Metric(Record):
    """One series of a run. Its points are `MetricPoint`."""

    table: ClassVar[str] = "metric_series"

    run_id: Annotated[UUID, FieldFacts("Run", ValueType.LINK, is_public=True)]
    key: Annotated[str, FieldFacts("Metric", ValueType.NAME, is_public=True)]
    kind: Annotated[str, FieldFacts("Kind", ValueType.CHOICE, is_public=True)]
    dimensions: Annotated[dict, FieldFacts("Dimensions", ValueType.MAP, is_public=True, public_cut="app.accounts.sharing.public.machines.machines:MachineNames.hide_dimensions")] = Field(default_factory=dict)
    # A title someone gave its chart. None: the key is the name.
    name: Annotated[str | None, FieldFacts("Name", ValueType.NAME, home=Key("settings", "title", table="chart_settings"))] = None
    goal: Annotated[MetricGoal | None, FieldFacts("Better when", ValueType.CHOICE, home=Column("goal", table="headline_metrics"))] = None
    # How several points of one step, or several parts of one label, become one number.
    agg: Annotated[str | None, FieldFacts("Combined by", ValueType.CHOICE, is_public=True)] = None
    last_value: Annotated[float | None, FieldFacts("Last value", ValueType.NUMBER, is_public=True)] = None
    last_step_index: Annotated[int | None, FieldFacts("Last step", ValueType.NUMBER, unit=Unit.STEP, is_public=True)] = None
    first_step_index: Annotated[int | None, FieldFacts("First step", ValueType.NUMBER, unit=Unit.STEP, is_public=True)] = None
    min_value: Annotated[float | None, FieldFacts("Min", ValueType.NUMBER, is_public=True)] = None
    max_value: Annotated[float | None, FieldFacts("Max", ValueType.NUMBER, is_public=True)] = None
    point_count: Annotated[int | None, FieldFacts("Points", ValueType.COUNT, is_public=True)] = None
    first_wall_clock: Annotated[datetime | None, FieldFacts("First logged", ValueType.TIME, is_public=True)] = None
    last_wall_clock: Annotated[datetime | None, FieldFacts("Last logged", ValueType.TIME, is_public=True)] = None
    x_axis: Annotated[str, FieldFacts("Drawn over", ValueType.CHOICE, is_public=True)] = "step"
    has_labeled_points: Annotated[bool, FieldFacts("Has labelled points", ValueType.YES_NO, is_public=True)] = False
    has_event_anchors: Annotated[bool, FieldFacts("Links to timeline events", ValueType.YES_NO, is_public=True, home=Column("has_span_anchors"))] = Field(False, validation_alias=AliasChoices("has_event_anchors", "has_span_anchors"))
    has_rollout_links: Annotated[bool, FieldFacts("Links to rollouts", ValueType.YES_NO, is_public=True, home=Column("has_trial_links"))] = Field(False, validation_alias=AliasChoices("has_rollout_links", "has_trial_links"))
    origin: Annotated[str, FieldFacts("Comes from", ValueType.CHOICE, is_public=True)] = "logged"
    provenance: Annotated[dict | None, FieldFacts("How it was made", ValueType.BLOCK, is_public=True, public_cut="app.accounts.sharing.schemas:cut_provenance")] = None
