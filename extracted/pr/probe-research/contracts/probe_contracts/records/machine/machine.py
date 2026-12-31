"""Machine: a computer with GPUs that Probe watches, and what it last reported."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ...compute import Capacity, InstallMode, NodeKeySource, NodeState, Pricing
from ..field_facts import OPEN_FIELD, Column, FieldFacts, Key, Unit, ValueType, Worked
from ..records import Record


class Machine(Record):
    """A machine (a "node" in the code and the API). Its GPUs are `Gpu`, its curves `Metric`s kept by machine."""

    table: ClassVar[str] = "nodes"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    node_key: Annotated[str, FieldFacts("ID at the provider", ValueType.TEXT)]
    node_key_source: Annotated[NodeKeySource, FieldFacts("ID comes from", ValueType.CHOICE)]
    cluster_id: Annotated[UUID | None, FieldFacts("Cluster", ValueType.LINK)] = None
    display_name: Annotated[str | None, FieldFacts("Name", ValueType.NAME)] = None
    hostname: Annotated[str | None, FieldFacts("Hostname", ValueType.TEXT)] = None
    state: Annotated[NodeState, FieldFacts("Status", ValueType.STATUS)]
    state_reason: Annotated[str | None, FieldFacts("Why", ValueType.TEXT)] = None
    state_changed_at: Annotated[datetime, FieldFacts("Status since", ValueType.TIME)]
    install_mode: Annotated[InstallMode, FieldFacts("Set up as", ValueType.CHOICE)]
    capacity: Annotated[Capacity | None, FieldFacts("Owned or rented", ValueType.CHOICE)] = None
    ephemeral: Annotated[bool, FieldFacts("Short-lived", ValueType.YES_NO)] = False
    provider: Annotated[str | None, FieldFacts("Provider", ValueType.CHOICE)] = None
    instance_id: Annotated[str | None, FieldFacts("Instance", ValueType.TEXT)] = None
    instance_type: Annotated[str | None, FieldFacts("Type", ValueType.TEXT)] = None
    region: Annotated[str | None, FieldFacts("Region", ValueType.TEXT)] = None
    zone: Annotated[str | None, FieldFacts("Zone", ValueType.TEXT)] = None
    pricing: Annotated[Pricing | None, FieldFacts("Pricing", ValueType.CHOICE)] = None
    hourly_rate_usd: Annotated[float | None, FieldFacts("Price", ValueType.NUMBER, unit=Unit.USD_PER_HOUR)] = None
    rate_source: Annotated[str | None, FieldFacts("Price comes from", ValueType.CHOICE)] = None
    gpus: Annotated[list[dict], FieldFacts("GPUs", ValueType.LINK, is_list=True, home=Worked("app.compute.reads.reads:load_gpus"))] = Field(default_factory=list)
    held_by: Annotated[str | None, FieldFacts("Held by", ValueType.ACCESS, home=Column("held_by", table="compute_targets"))] = None
    held_reason: Annotated[str | None, FieldFacts("Why held", ValueType.TEXT, home=Column("held_reason", table="compute_targets"))] = None
    held_since: Annotated[datetime | None, FieldFacts("Held since", ValueType.TIME, home=Column("held_since", table="compute_targets"))] = None
    daemon_version: Annotated[str | None, FieldFacts("Probe version", ValueType.TEXT)] = None
    last_report_at: Annotated[datetime | None, FieldFacts("Last report", ValueType.TIME)] = None
    enrolled_at: Annotated[datetime, FieldFacts("Registered", ValueType.TIME)]
    retired_at: Annotated[datetime | None, FieldFacts("Removed", ValueType.TIME)] = None
    labels: Annotated[dict, FieldFacts("Labels", ValueType.MAP)] = Field(default_factory=dict)
    inventory: Annotated[dict, OPEN_FIELD] = Field(default_factory=dict)
    # Keys of `inventory` and of the last report our code reads.
    memory_bytes: Annotated[int | None, FieldFacts("Memory", ValueType.NUMBER, unit=Unit.BYTE, home=Key("inventory", "memory_bytes"))] = None
    ip_addresses: Annotated[list[str], FieldFacts("Address", ValueType.TEXT, is_list=True, home=Key("inventory", "ip_addresses"))] = Field(default_factory=list)
    disks: Annotated[list[dict], FieldFacts("Disks", ValueType.BLOCK, is_list=True, home=Key("inventory", "disks"))] = Field(default_factory=list)
    missing_rights: Annotated[list[str], FieldFacts("Cannot read", ValueType.TEXT, is_list=True, home=Key("inventory", "missing_rights"))] = Field(default_factory=list)
    last_report: Annotated[dict | None, FieldFacts("Last report", ValueType.BLOCK)] = None
    health: Annotated[dict | None, FieldFacts("Health", ValueType.BLOCK, home=Key("last_report", "health"))] = None
    reported_gpus: Annotated[list[dict], FieldFacts("GPUs in the last report", ValueType.BLOCK, is_list=True, home=Key("last_report", "gpus"))] = Field(default_factory=list)
    jobs: Annotated[list[dict], FieldFacts("Jobs in the last report", ValueType.BLOCK, is_list=True, home=Key("last_report", "jobs"))] = Field(default_factory=list)
    sent_at: Annotated[str | None, FieldFacts("Report sent", ValueType.TIME, home=Key("last_report", "sent_at"))] = None
    boot_id: Annotated[str | None, FieldFacts("Boot", ValueType.TEXT, home=Key("last_report", "boot_id"))] = None
    is_stopping: Annotated[bool | None, FieldFacts("Shutting down", ValueType.YES_NO, home=Key("last_report", "is_stopping"))] = None
    self_update: Annotated[dict | None, FieldFacts("Update of Probe", ValueType.BLOCK, home=Key("last_report", "self_update"))] = None
    activity: Annotated[dict | None, FieldFacts("Activity", ValueType.BLOCK, home=Key("last_report", "activity"))] = None
