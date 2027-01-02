"""Experiment: a leaf project that answers one question and holds runs."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import AliasChoices, Field

from ..field_facts import PUBLIC_OPEN_FIELD, Column, FieldFacts, Key, ValueType, Worked
from ..records import Record
from .vocabulary import ExperimentOutcome, FieldSource


class Experiment(Record):
    """An experiment as every surface reads it."""

    table: ClassVar[str] = "experiments"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT, is_public=True)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    project_id: Annotated[UUID, FieldFacts("Project", ValueType.LINK, is_public=True)]
    slug: Annotated[str, FieldFacts("Address", ValueType.TEXT, is_public=True)]
    # A plain `str` over a nullable column: an unnamed experiment reads as its slug.
    name: Annotated[str, FieldFacts("Name", ValueType.NAME, is_public=True)]
    question: Annotated[str, FieldFacts("Question", ValueType.TEXT, is_public=True)]
    description: Annotated[str | None, FieldFacts("Description", ValueType.TEXT, home=Worked("app.projects.experiments.experiments:fetch_experiments_page"))] = None
    # Server-stamped creator (0081): 'user:<uuid>' | 'ingest:<token-uuid>'. NULL on
    # pre-0081 rows, which read as "unknown", never as either side of agent/human.
    created_by: Annotated[str | None, FieldFacts("Created by", ValueType.PERSON)] = None
    tags: Annotated[list[str], FieldFacts("Tags", ValueType.TEXT, is_public=True, home=Key("legacy", "tags"), is_list=True)] = Field(default_factory=list)
    #: Headline scalars: what this ACHIEVED, one value with no step axis.
    summary_metrics: Annotated[dict, FieldFacts("Summary", ValueType.MAP, home=Worked("app.projects.experiments.experiments:fetch_experiments_page"))] = Field(
        default_factory=dict, validation_alias=AliasChoices("summary_metrics", "summary"),
    )
    # Page metadata is private. The pins service filters placements before returning them.
    view_layout: Annotated[dict | None, FieldFacts("Page layout", ValueType.BLOCK)] = None
    metadata: Annotated[dict, replace(PUBLIC_OPEN_FIELD, home=Worked("app.projects.experiments.experiments:fetch_experiments_page"))] = Field(default_factory=dict)
    created_at: Annotated[datetime, FieldFacts("Created", ValueType.TIME, is_public=True)]
    updated_at: Annotated[datetime, FieldFacts("Updated", ValueType.TIME, is_public=True)]
    # Served by the light experiment reads (`ProjectExperimentOut`), never by the frozen `ExperimentOut`.
    legacy_slug: Annotated[str | None, FieldFacts("Old name", ValueType.NAME)] = None
    status: Annotated[str | None, FieldFacts("Status", ValueType.STATUS, home=Worked("probe_contracts.records.experiment.status:get_experiment_status"))] = None
    status_groups: Annotated[dict[str, int] | None, FieldFacts("Runs by status", ValueType.MAP, home=Worked("probe_contracts.records.run.status:count_run_groups"))] = None
    parent: Annotated[dict | None, FieldFacts("Came from", ValueType.LINK, home=Worked("app.projects.workspaces.canvas.parents:pick_main_parents"))] = None
    conclusion: Annotated[str | None, FieldFacts("Conclusion", ValueType.TEXT, is_public=True)] = None
    conclusion_source: Annotated[FieldSource | None, FieldFacts("Conclusion written by", ValueType.CHOICE, is_public=True)] = None
    conclusion_by: Annotated[str | None, FieldFacts("Concluded by", ValueType.PERSON)] = None
    outcome: Annotated[ExperimentOutcome | None, FieldFacts("Outcome", ValueType.CHOICE)] = None
    outcome_reason: Annotated[str | None, FieldFacts("Why", ValueType.TEXT)] = None
    outcome_source: Annotated[FieldSource | None, FieldFacts("Outcome written by", ValueType.CHOICE)] = None
    outcome_by: Annotated[str | None, FieldFacts("Outcome set by", ValueType.PERSON)] = None
    #: Its headline metric: its own, else its project's.
    metric_key: Annotated[str | None, FieldFacts("Main metric", ValueType.LINK, home=Column("metric_key", table="headline_metrics"))] = None
    run_count: Annotated[int | None, FieldFacts("Runs", ValueType.COUNT, home=Worked("app.projects.run_counts.reads:fetch_address_counts"))] = None
    hidden: Annotated[bool, FieldFacts("Hidden", ValueType.YES_NO, is_public=True)] = False
    trash_id: Annotated[UUID | None, FieldFacts("In the trash", ValueType.LINK)] = None
    origin_session_id: Annotated[str | None, FieldFacts("Session", ValueType.LINK)] = None
    # Keys of `metadata` our code reads.
    overview: Annotated[dict | None, FieldFacts("Page", ValueType.BLOCK, is_public=True, home=Key("metadata", "overview"))] = None
    generated_fields: Annotated[list[str], FieldFacts("Written by Probe", ValueType.TEXT, is_public=True, is_list=True, home=Key("metadata", "generated_fields"))] = Field(default_factory=list)
