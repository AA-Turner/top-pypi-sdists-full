"""TimelineEvent: one timed piece of a run (a step, a rollout, a tool call), nested under a parent event."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import AliasChoices, Field

from ..field_facts import PUBLIC_OPEN_FIELD, Column, FieldFacts, Key, Unit, ValueType, Worked
from ..records import Record


class TimelineEvent(Record):
    """A timeline event as every surface reads it."""

    table: ClassVar[str] = "spans"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT, is_public=True)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    run_id: Annotated[UUID, FieldFacts("Run", ValueType.LINK, is_public=True)]
    parent_event_id: Annotated[UUID | None, FieldFacts("Parent", ValueType.LINK, is_public=True, home=Column("parent_span_id"))] = None
    event_type: Annotated[str, FieldFacts("Type", ValueType.CHOICE, is_public=True, home=Column("span_type"))]
    name: Annotated[str | None, FieldFacts("Name", ValueType.NAME, is_public=True, public_cut="app.accounts.sharing.public.machines.timeline_events:cut_name")] = None
    step_index: Annotated[int | None, FieldFacts("Step", ValueType.NUMBER, unit=Unit.STEP, is_public=True)] = None
    external_key: Annotated[str | None, FieldFacts("Key at the sender", ValueType.TEXT)] = None
    provider: Annotated[str | None, FieldFacts("Provider", ValueType.CHOICE, is_public=True)] = None
    status: Annotated[str, FieldFacts("Status", ValueType.STATUS, is_public=True)]
    started_at: Annotated[datetime, FieldFacts("Started", ValueType.TIME, is_public=True)]
    ended_at: Annotated[datetime | None, FieldFacts("Finished", ValueType.TIME, is_public=True)] = None
    attributes: Annotated[dict, replace(PUBLIC_OPEN_FIELD, public_cut="app.accounts.sharing.public.machines.answers:cut_event_attributes")] = Field(default_factory=dict)
    #: Headline scalars: what this ACHIEVED, one value with no step axis.
    summary_metrics: Annotated[dict, FieldFacts("Summary", ValueType.MAP, is_public=True, public_cut="app.accounts.sharing.public.close_facts:build_public_summary", home=Column("summary"))] = Field(
        default_factory=dict, validation_alias=AliasChoices("summary_metrics", "summary"),
    )
    # Below-run coordinate (0059): the canonical coords map and its hash.
    dimensions: Annotated[dict, FieldFacts("Labels", ValueType.MAP, is_public=True, public_cut="app.accounts.sharing.public.machines.machines:MachineNames.hide_dimensions")] = Field(default_factory=dict)
    dims_hash: Annotated[str | None, FieldFacts("Label key", ValueType.TEXT, is_public=True, public_cut="app.runs.telemetry.metric_store.variant_order:KeyedOrder.get_rank")] = None
    created_at: Annotated[datetime, FieldFacts("Created", ValueType.TIME, is_public=True)]
    # Keys of `attributes` our code reads.
    outcome: Annotated[str | None, FieldFacts("Outcome", ValueType.CHOICE, is_public=True, home=Key("attributes", "outcome"))] = None
    reason: Annotated[str | None, FieldFacts("Reason", ValueType.TEXT, home=Key("attributes", "reason"))] = None
    exit_code: Annotated[int | None, FieldFacts("Exit code", ValueType.NUMBER, is_public=True, home=Key("attributes", "exit_code"))] = None
    exception: Annotated[list[dict], FieldFacts("Error", ValueType.BLOCK, is_public=True, public_cut="app.accounts.sharing.public.machines.timeline_events:cut_exception", is_list=True, home=Key("attributes", "exception"))] = Field(default_factory=list)
    context: Annotated[dict | None, FieldFacts("Error happened during", ValueType.BLOCK, home=Key("attributes", "context"))] = None
    extra: Annotated[dict | None, FieldFacts("More about the error", ValueType.BLOCK, home=Key("attributes", "extra"))] = None
    role: Annotated[str | None, FieldFacts("Role", ValueType.CHOICE, is_public=True, home=Key("attributes", "role"))] = None
    argv: Annotated[list[str], FieldFacts("Command", ValueType.TEXT, is_list=True, home=Key("attributes", "argv"))] = Field(default_factory=list)
    environment: Annotated[dict | None, FieldFacts("Environment", ValueType.BLOCK, is_public=True, public_cut="app.accounts.sharing.public.machines.timeline_events:cut_environment", home=Key("attributes", "environment"))] = None
    attempt: Annotated[int | None, FieldFacts("Attempt of the run", ValueType.NUMBER, home=Key("attributes", "write_epoch"))] = None
    event_source: Annotated[str | None, FieldFacts("Reported by", ValueType.CHOICE, is_public=True, home=Key("attributes", "source"))] = None
    reasoning_sequence: Annotated[int | None, FieldFacts("Order of the thought", ValueType.NUMBER, is_public=True, home=Key("attributes", "reasoning_sequence"))] = None
    is_failed: Annotated[bool, FieldFacts("Failed", ValueType.YES_NO, is_public=True, home=Worked("probe_contracts.records.timeline_event.status:is_failed_event"))] = False
