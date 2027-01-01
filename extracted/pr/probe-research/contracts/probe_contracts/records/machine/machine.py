"""Machine: a computer with GPUs that Probe watches, and what it last reported."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..field_facts import OPEN_FIELD, Column, FieldFacts, Key, Unit, ValueType, Worked
from ..records import Record
from .vocabulary import Capacity, InstallMode, MachineKeySource, MachineState, Pricing


class Machine(Record):
    """One reporting machine. Its GPUs are `Gpu`, its curves `Metric`s kept by machine."""

    table: ClassVar[str] = "machines"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    machine_key: Annotated[str, FieldFacts("ID at the provider", ValueType.TEXT)]
    machine_key_source: Annotated[MachineKeySource, FieldFacts("ID comes from", ValueType.CHOICE)]
    cluster_id: Annotated[UUID | None, FieldFacts("Cluster", ValueType.LINK)] = None
    display_name: Annotated[str | None, FieldFacts("Name", ValueType.NAME)] = None
    hostname: Annotated[str | None, FieldFacts("Hostname", ValueType.TEXT)] = None
    state: Annotated[MachineState, FieldFacts("Status", ValueType.STATUS)]
    state_reason: Annotated[str | None, FieldFacts("Why", ValueType.TEXT)] = None
    #: Whether Compute has a page for it, so a link to it opens something.
    has_page: Annotated[
        bool | None,
        FieldFacts(
            "Has a page",
            ValueType.YES_NO,
            home=Worked("app.compute.liveness.liveness:has_machine_page"),
        ),
    ] = None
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
    hourly_rate_usd: Annotated[
        float | None, FieldFacts("Price", ValueType.NUMBER, unit=Unit.USD_PER_HOUR)
    ] = None
    rate_source: Annotated[str | None, FieldFacts("Price comes from", ValueType.CHOICE)] = None
    gpus: Annotated[
        list[dict],
        FieldFacts(
            "GPUs", ValueType.LINK, is_list=True, home=Worked("app.compute.reads.reads:load_gpus")
        ),
    ] = Field(default_factory=list)
    held_by: Annotated[
        str | None,
        FieldFacts("Held by", ValueType.ACCESS, home=Column("held_by", table="compute_targets")),
    ] = None
    held_reason: Annotated[
        str | None,
        FieldFacts("Why held", ValueType.TEXT, home=Column("held_reason", table="compute_targets")),
    ] = None
    held_since: Annotated[
        datetime | None,
        FieldFacts(
            "Held since", ValueType.TIME, home=Column("held_since", table="compute_targets")
        ),
    ] = None
    daemon_version: Annotated[str | None, FieldFacts("Probe version", ValueType.TEXT)] = None
    last_report_at: Annotated[datetime | None, FieldFacts("Last report", ValueType.TIME)] = None
    enrolled_at: Annotated[datetime, FieldFacts("Registered", ValueType.TIME)]
    retired_at: Annotated[datetime | None, FieldFacts("Removed", ValueType.TIME)] = None
    labels: Annotated[dict, FieldFacts("Labels", ValueType.MAP)] = Field(default_factory=dict)
    inventory: Annotated[dict, OPEN_FIELD] = Field(default_factory=dict)
    # Keys of `inventory` and of the last report our code reads.
    memory_bytes: Annotated[
        int | None,
        FieldFacts(
            "Memory", ValueType.NUMBER, unit=Unit.BYTE, home=Key("inventory", "memory_bytes")
        ),
    ] = None
    ip_addresses: Annotated[
        list[str],
        FieldFacts("Address", ValueType.TEXT, is_list=True, home=Key("inventory", "ip_addresses")),
    ] = Field(default_factory=list)
    disks: Annotated[
        list[dict],
        FieldFacts("Disks", ValueType.BLOCK, is_list=True, home=Key("inventory", "disks")),
    ] = Field(default_factory=list)
    missing_rights: Annotated[
        list[str],
        FieldFacts(
            "Cannot read", ValueType.TEXT, is_list=True, home=Key("inventory", "missing_rights")
        ),
    ] = Field(default_factory=list)
    last_report: Annotated[dict | None, FieldFacts("Last report", ValueType.BLOCK)] = None
    health: Annotated[
        dict | None, FieldFacts("Health", ValueType.BLOCK, home=Key("last_report", "health"))
    ] = None
    reported_gpus: Annotated[
        list[dict],
        FieldFacts(
            "GPUs in the last report",
            ValueType.BLOCK,
            is_list=True,
            home=Key("last_report", "gpus"),
        ),
    ] = Field(default_factory=list)
    jobs: Annotated[
        list[dict],
        FieldFacts(
            "Jobs in the last report",
            ValueType.BLOCK,
            is_list=True,
            home=Key("last_report", "jobs"),
        ),
    ] = Field(default_factory=list)
    sent_at: Annotated[
        str | None, FieldFacts("Report sent", ValueType.TIME, home=Key("last_report", "sent_at"))
    ] = None
    boot_id: Annotated[
        str | None, FieldFacts("Boot", ValueType.TEXT, home=Key("last_report", "boot_id"))
    ] = None
    is_stopping: Annotated[
        bool | None,
        FieldFacts("Shutting down", ValueType.YES_NO, home=Key("last_report", "is_stopping")),
    ] = None
    self_update: Annotated[
        dict | None,
        FieldFacts("Update of Probe", ValueType.BLOCK, home=Key("last_report", "self_update")),
    ] = None
    activity: Annotated[
        dict | None, FieldFacts("Activity", ValueType.BLOCK, home=Key("last_report", "activity"))
    ] = None

    # GPU activity and hardware on the detail read. Missing observations stay unknown.
    gpu_utilization_5m_percent: Annotated[
        float | None,
        FieldFacts(
            "GPU utilization",
            ValueType.NUMBER,
            unit=Unit.PERCENT,
            home=Worked("app.compute.reads.machine.activity:build_activity"),
        ),
    ] = None
    reporting_gpus_5m: Annotated[
        int | None,
        FieldFacts(
            "GPUs reporting in five minutes",
            ValueType.COUNT,
            home=Worked("app.compute.reads.machine.activity:build_activity"),
        ),
    ] = None
    gpus_in_use: Annotated[
        int | None,
        FieldFacts(
            "GPUs in use",
            ValueType.COUNT,
            home=Worked("app.compute.reads.machine.activity:build_activity"),
        ),
    ] = None
    gpu_utilization_percent: Annotated[
        float | None,
        FieldFacts(
            "Average GPU utilization",
            ValueType.NUMBER,
            unit=Unit.PERCENT,
            home=Worked("app.compute.reads.machine.activity:build_activity"),
        ),
    ] = None
    reporting_gpus: Annotated[
        int | None,
        FieldFacts(
            "GPUs reporting utilization",
            ValueType.COUNT,
            home=Worked("app.compute.reads.machine.activity:build_activity"),
        ),
    ] = None
    highest_vram_percent: Annotated[
        float | None,
        FieldFacts(
            "Highest VRAM use",
            ValueType.NUMBER,
            unit=Unit.PERCENT,
            home=Worked("app.compute.reads.machine.activity:build_activity"),
        ),
    ] = None
    highest_vram_device: Annotated[
        str | None,
        FieldFacts(
            "GPU with highest VRAM use",
            ValueType.TEXT,
            home=Worked("app.compute.reads.machine.activity:build_activity"),
        ),
    ] = None
    highest_vram_free_bytes: Annotated[
        int | None,
        FieldFacts(
            "Free on that GPU",
            ValueType.NUMBER,
            unit=Unit.BYTE,
            home=Worked("app.compute.reads.machine.activity:build_activity"),
        ),
    ] = None
    reporting_vram_gpus: Annotated[
        int | None,
        FieldFacts(
            "GPUs reporting VRAM",
            ValueType.COUNT,
            home=Worked("app.compute.reads.machine.activity:build_activity"),
        ),
    ] = None
    largest_free_vram_is_slice: Annotated[
        bool | None,
        FieldFacts(
            "Largest space is on a slice",
            ValueType.YES_NO,
            home=Worked("app.compute.reads.machine.activity:build_activity"),
        ),
    ] = None
    responding_gpu_count: Annotated[
        int | None,
        FieldFacts(
            "GPUs responding",
            ValueType.COUNT,
            home=Worked("app.compute.reads.machine.activity:build_activity"),
        ),
    ] = None
    fullest_disk_mount: Annotated[
        str | None,
        FieldFacts(
            "Fullest disk",
            ValueType.TEXT,
            home=Worked("app.compute.reads.machine.activity:build_activity"),
        ),
    ] = None
    network_error_count: Annotated[
        int | None,
        FieldFacts(
            "Network errors in the last hour",
            ValueType.COUNT,
            home=Worked("app.compute.reads.machine.activity:build_activity"),
        ),
    ] = None
    used_ram_bytes: Annotated[
        int | None,
        FieldFacts(
            "System RAM used",
            ValueType.NUMBER,
            unit=Unit.BYTE,
            home=Worked("app.compute.reads.machine.activity:build_activity"),
        ),
    ] = None
