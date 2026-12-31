"""Gpu: one GPU, or one slice of a split GPU, of a machine."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..field_facts import OPEN_FIELD, Column, FieldFacts, Unit, ValueType, Worked
from ..records import Record
from .status import GpuStatus


class Gpu(Record):
    """A GPU of a machine."""

    table: ClassVar[str] = "node_gpus"

    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    node_id: Annotated[UUID, FieldFacts("Machine", ValueType.LINK)]
    gpu_uuid: Annotated[str, FieldFacts("ID", ValueType.TEXT)]
    index: Annotated[int, FieldFacts("Number", ValueType.NUMBER)]
    model: Annotated[str | None, FieldFacts("Model", ValueType.TEXT)] = None
    architecture: Annotated[str | None, FieldFacts("Architecture", ValueType.TEXT)] = None
    memory_bytes: Annotated[int | None, FieldFacts("VRAM", ValueType.NUMBER, unit=Unit.BYTE)] = None
    mig_parent_uuid: Annotated[str | None, FieldFacts("Slice of", ValueType.LINK)] = None
    mig_profile: Annotated[str | None, FieldFacts("Split into", ValueType.TEXT)] = None
    fabric_cluster_uuid: Annotated[str | None, FieldFacts("Linked group", ValueType.TEXT)] = None
    fabric_clique_id: Annotated[int | None, FieldFacts("Linked group part", ValueType.NUMBER)] = None
    utilization_percent: Annotated[float | None, FieldFacts("Utilization", ValueType.NUMBER, unit=Unit.PERCENT, home=Worked("app.compute.reads.reads:load_gpus"))] = None
    occupants: Annotated[list[dict], FieldFacts("Used by", ValueType.LINK, is_list=True, home=Worked("app.compute.reads.reads:load_gpus"))] = Field(default_factory=list)
    status: Annotated[GpuStatus | None, FieldFacts("Status", ValueType.STATUS, home=Worked("app.compute.gpu_cards:get_gpu_statuses"))] = None
    rate_usd_per_gpu_hour: Annotated[float | None, FieldFacts("Price", ValueType.NUMBER, unit=Unit.USD_PER_HOUR, home=Column("rate_usd_per_gpu_hour", table="gpu_hours"))] = None
    first_seen_at: Annotated[datetime, FieldFacts("First seen", ValueType.TIME)]
    last_seen_at: Annotated[datetime, FieldFacts("Last seen", ValueType.TIME)]
    gone_at: Annotated[datetime | None, FieldFacts("Gone", ValueType.TIME)] = None
    facts: Annotated[dict | None, OPEN_FIELD] = None
