from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.server_usage_binding_type_1 import ServerUsageBindingType1
from ..models.server_usage_binding_type_2_type_1 import ServerUsageBindingType2Type1
from ..models.server_usage_binding_type_3_type_1 import ServerUsageBindingType3Type1
from ..models.server_usage_group import ServerUsageGroup
from ..models.server_usage_measured_binding import ServerUsageMeasuredBinding
from ..models.server_usage_problems_item import ServerUsageProblemsItem
from ..models.server_usage_source import ServerUsageSource
from ..models.server_usage_status import ServerUsageStatus
from ..models.server_usage_supplier import ServerUsageSupplier

if TYPE_CHECKING:
    from ..models.server_filesystem import ServerFilesystem
    from ..models.server_unit_usage import ServerUnitUsage


T = TypeVar("T", bound="ServerUsage")


@_attrs_define
class ServerUsage:
    """
    Attributes:
        box (str): The server's hostname.
        role (str): The box's role label (`hosting-worker`, `mail-relay`, `cluster-node`, `owned-egress`, `privatenet-
            gateway`, `launch`, or the supplier's label for an unmonitored server).
        status (ServerUsageStatus):
        problems (list[ServerUsageProblemsItem]):
        region (str):
        pool (str):
        sites (int | None):
        site_capacity (int | None):
        accepts_deploys (bool | None):
        measured_capacity (int | None): P6b-005: the site ceiling the box's MEASURED disk, RAM and CPU allow (written
            every 30 min). Null when never measured or not a hosting box.
        measured_binding (ServerUsageMeasuredBinding): What runs out first at the measured reading; empty when
            unmeasured.
        measured_at (datetime.datetime | None): When the measured ceiling was read.
        measured_fresh (bool): Whether the measured reading is fresh enough to place on (younger than 2 hours). False
            falls placement back to the typed `site_capacity`.
        effective_capacity (int | None): The ceiling placement claims on: `measured_capacity` while fresh, else
            `site_capacity` (Worker.effective_capacity). Null for a box that hosts no sites.
        sites_room (int | None): More sites placement will put here before it refuses: `effective_capacity - sites`,
            never negative.
        sites_arrivals_7d (int | None): Sites placed on this box in the last 7 days.
        sites_days_to_full (float | None): Days until `sites_room` reaches 0 at the last 7 days' arrival rate. Null when
            nothing arrived in 7 days (no forecast).
        disk_used_fraction (float):
        inode_used_fraction (float):
        days_to_full (float | None):
        memory_total_bytes (int):
        memory_used_fraction (float):
        memory_available_low_bytes (int | None): Lowest MemAvailable over 7 days.
        cores (int):
        cpu_busy_p95_fraction (float | None): Busy share of all cores at the 7-day 95th percentile; null when it could
            not be read.
        sites_fit (int | None): How many more sites fit on real resources: the smallest of disk, RAM and CPU. Null on a
            box that hosts no sites or has no measurement.
        binding (None | ServerUsageBindingType1 | ServerUsageBindingType2Type1 | ServerUsageBindingType3Type1): The
            resource that runs out first.
        fit_disk (int | None): Sites that fit on disk alone.
        fit_ram (int | None): Sites that fit in RAM alone.
        fit_cpu (int | None): Sites that fit on CPU alone.
        fit_measured (bool): True when the per-site cost was measured on this box; false when the fleet median was used.
        cpu_busy_fraction (float | None):
        load15 (float | None):
        load_per_core (float | None):
        seconds_since_report (float | None):
        filesystems (list[ServerFilesystem]):
        group (ServerUsageGroup):
        sub_roles (list[str]): What a cluster node carries, from its node roles and taints plus what is scheduled on it
            (e.g. `control-plane`, `etcd`, `observability`, `database` for a CloudNativePG instance, `managed-db`).
        units (list[ServerUnitUsage]):
        supplier (ServerUsageSupplier): Which supplier inventory lists it; empty when none does.
        source (ServerUsageSource): Where the figures come from: node exporter, the CI box health reporter, or nothing.
        agent_expected (bool): False for groups that carry no V2 agent by design (customer_compute, launch, v1).
        size (str): Plan or product from the supplier (`cpx32`, `AX102-3-LTD`); empty when unknown.
        label (str): The customer's own name for a Zinn® Compute server; empty otherwise.
    """

    box: str
    role: str
    status: ServerUsageStatus
    problems: list[ServerUsageProblemsItem]
    region: str
    pool: str
    sites: int | None
    site_capacity: int | None
    accepts_deploys: bool | None
    measured_capacity: int | None
    measured_binding: ServerUsageMeasuredBinding
    measured_at: datetime.datetime | None
    measured_fresh: bool
    effective_capacity: int | None
    sites_room: int | None
    sites_arrivals_7d: int | None
    sites_days_to_full: float | None
    disk_used_fraction: float
    inode_used_fraction: float
    days_to_full: float | None
    memory_total_bytes: int
    memory_used_fraction: float
    memory_available_low_bytes: int | None
    cores: int
    cpu_busy_p95_fraction: float | None
    sites_fit: int | None
    binding: None | ServerUsageBindingType1 | ServerUsageBindingType2Type1 | ServerUsageBindingType3Type1
    fit_disk: int | None
    fit_ram: int | None
    fit_cpu: int | None
    fit_measured: bool
    cpu_busy_fraction: float | None
    load15: float | None
    load_per_core: float | None
    seconds_since_report: float | None
    filesystems: list[ServerFilesystem]
    group: ServerUsageGroup
    sub_roles: list[str]
    units: list[ServerUnitUsage]
    supplier: ServerUsageSupplier
    source: ServerUsageSource
    agent_expected: bool
    size: str
    label: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        box = self.box

        role = self.role

        status = self.status.value

        problems = []
        for problems_item_data in self.problems:
            problems_item = problems_item_data.value
            problems.append(problems_item)

        region = self.region

        pool = self.pool

        sites: int | None
        sites = self.sites

        site_capacity: int | None
        site_capacity = self.site_capacity

        accepts_deploys: bool | None
        accepts_deploys = self.accepts_deploys

        measured_capacity: int | None
        measured_capacity = self.measured_capacity

        measured_binding = self.measured_binding.value

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        measured_fresh = self.measured_fresh

        effective_capacity: int | None
        effective_capacity = self.effective_capacity

        sites_room: int | None
        sites_room = self.sites_room

        sites_arrivals_7d: int | None
        sites_arrivals_7d = self.sites_arrivals_7d

        sites_days_to_full: float | None
        sites_days_to_full = self.sites_days_to_full

        disk_used_fraction = self.disk_used_fraction

        inode_used_fraction = self.inode_used_fraction

        days_to_full: float | None
        days_to_full = self.days_to_full

        memory_total_bytes = self.memory_total_bytes

        memory_used_fraction = self.memory_used_fraction

        memory_available_low_bytes: int | None
        memory_available_low_bytes = self.memory_available_low_bytes

        cores = self.cores

        cpu_busy_p95_fraction: float | None
        cpu_busy_p95_fraction = self.cpu_busy_p95_fraction

        sites_fit: int | None
        sites_fit = self.sites_fit

        binding: None | str
        if isinstance(self.binding, ServerUsageBindingType1):
            binding = self.binding.value
        elif isinstance(self.binding, ServerUsageBindingType2Type1):
            binding = self.binding.value
        elif isinstance(self.binding, ServerUsageBindingType3Type1):
            binding = self.binding.value
        else:
            binding = self.binding

        fit_disk: int | None
        fit_disk = self.fit_disk

        fit_ram: int | None
        fit_ram = self.fit_ram

        fit_cpu: int | None
        fit_cpu = self.fit_cpu

        fit_measured = self.fit_measured

        cpu_busy_fraction: float | None
        cpu_busy_fraction = self.cpu_busy_fraction

        load15: float | None
        load15 = self.load15

        load_per_core: float | None
        load_per_core = self.load_per_core

        seconds_since_report: float | None
        seconds_since_report = self.seconds_since_report

        filesystems = []
        for filesystems_item_data in self.filesystems:
            filesystems_item = filesystems_item_data.to_dict()
            filesystems.append(filesystems_item)

        group = self.group.value

        sub_roles = self.sub_roles

        units = []
        for units_item_data in self.units:
            units_item = units_item_data.to_dict()
            units.append(units_item)

        supplier = self.supplier.value

        source = self.source.value

        agent_expected = self.agent_expected

        size = self.size

        label = self.label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "box": box,
                "role": role,
                "status": status,
                "problems": problems,
                "region": region,
                "pool": pool,
                "sites": sites,
                "site_capacity": site_capacity,
                "accepts_deploys": accepts_deploys,
                "measured_capacity": measured_capacity,
                "measured_binding": measured_binding,
                "measured_at": measured_at,
                "measured_fresh": measured_fresh,
                "effective_capacity": effective_capacity,
                "sites_room": sites_room,
                "sites_arrivals_7d": sites_arrivals_7d,
                "sites_days_to_full": sites_days_to_full,
                "disk_used_fraction": disk_used_fraction,
                "inode_used_fraction": inode_used_fraction,
                "days_to_full": days_to_full,
                "memory_total_bytes": memory_total_bytes,
                "memory_used_fraction": memory_used_fraction,
                "memory_available_low_bytes": memory_available_low_bytes,
                "cores": cores,
                "cpu_busy_p95_fraction": cpu_busy_p95_fraction,
                "sites_fit": sites_fit,
                "binding": binding,
                "fit_disk": fit_disk,
                "fit_ram": fit_ram,
                "fit_cpu": fit_cpu,
                "fit_measured": fit_measured,
                "cpu_busy_fraction": cpu_busy_fraction,
                "load15": load15,
                "load_per_core": load_per_core,
                "seconds_since_report": seconds_since_report,
                "filesystems": filesystems,
                "group": group,
                "sub_roles": sub_roles,
                "units": units,
                "supplier": supplier,
                "source": source,
                "agent_expected": agent_expected,
                "size": size,
                "label": label,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.server_filesystem import ServerFilesystem  # noqa: PLC0415
        from ..models.server_unit_usage import ServerUnitUsage  # noqa: PLC0415

        d = dict(src_dict)
        box = d.pop("box")

        role = d.pop("role")

        status = ServerUsageStatus(d.pop("status"))

        problems = []
        _problems = d.pop("problems")
        for problems_item_data in _problems:
            problems_item = ServerUsageProblemsItem(problems_item_data)

            problems.append(problems_item)

        region = d.pop("region")

        pool = d.pop("pool")

        def _parse_sites(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        sites = _parse_sites(d.pop("sites"))

        def _parse_site_capacity(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        site_capacity = _parse_site_capacity(d.pop("site_capacity"))

        def _parse_accepts_deploys(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        accepts_deploys = _parse_accepts_deploys(d.pop("accepts_deploys"))

        def _parse_measured_capacity(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        measured_capacity = _parse_measured_capacity(d.pop("measured_capacity"))

        measured_binding = ServerUsageMeasuredBinding(d.pop("measured_binding"))

        def _parse_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        measured_at = _parse_measured_at(d.pop("measured_at"))

        measured_fresh = d.pop("measured_fresh")

        def _parse_effective_capacity(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        effective_capacity = _parse_effective_capacity(d.pop("effective_capacity"))

        def _parse_sites_room(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        sites_room = _parse_sites_room(d.pop("sites_room"))

        def _parse_sites_arrivals_7d(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        sites_arrivals_7d = _parse_sites_arrivals_7d(d.pop("sites_arrivals_7d"))

        def _parse_sites_days_to_full(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        sites_days_to_full = _parse_sites_days_to_full(d.pop("sites_days_to_full"))

        disk_used_fraction = d.pop("disk_used_fraction")

        inode_used_fraction = d.pop("inode_used_fraction")

        def _parse_days_to_full(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        days_to_full = _parse_days_to_full(d.pop("days_to_full"))

        memory_total_bytes = d.pop("memory_total_bytes")

        memory_used_fraction = d.pop("memory_used_fraction")

        def _parse_memory_available_low_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        memory_available_low_bytes = _parse_memory_available_low_bytes(d.pop("memory_available_low_bytes"))

        cores = d.pop("cores")

        def _parse_cpu_busy_p95_fraction(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_busy_p95_fraction = _parse_cpu_busy_p95_fraction(d.pop("cpu_busy_p95_fraction"))

        def _parse_sites_fit(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        sites_fit = _parse_sites_fit(d.pop("sites_fit"))

        def _parse_binding(
            data: object,
        ) -> None | ServerUsageBindingType1 | ServerUsageBindingType2Type1 | ServerUsageBindingType3Type1:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                binding_type_1 = ServerUsageBindingType1(data)

                return binding_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                binding_type_2_type_1 = ServerUsageBindingType2Type1(data)

                return binding_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                binding_type_3_type_1 = ServerUsageBindingType3Type1(data)

                return binding_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None | ServerUsageBindingType1 | ServerUsageBindingType2Type1 | ServerUsageBindingType3Type1, data
            )

        binding = _parse_binding(d.pop("binding"))

        def _parse_fit_disk(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        fit_disk = _parse_fit_disk(d.pop("fit_disk"))

        def _parse_fit_ram(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        fit_ram = _parse_fit_ram(d.pop("fit_ram"))

        def _parse_fit_cpu(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        fit_cpu = _parse_fit_cpu(d.pop("fit_cpu"))

        fit_measured = d.pop("fit_measured")

        def _parse_cpu_busy_fraction(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        cpu_busy_fraction = _parse_cpu_busy_fraction(d.pop("cpu_busy_fraction"))

        def _parse_load15(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        load15 = _parse_load15(d.pop("load15"))

        def _parse_load_per_core(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        load_per_core = _parse_load_per_core(d.pop("load_per_core"))

        def _parse_seconds_since_report(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        seconds_since_report = _parse_seconds_since_report(d.pop("seconds_since_report"))

        filesystems = []
        _filesystems = d.pop("filesystems")
        for filesystems_item_data in _filesystems:
            filesystems_item = ServerFilesystem.from_dict(filesystems_item_data)

            filesystems.append(filesystems_item)

        group = ServerUsageGroup(d.pop("group"))

        sub_roles = cast(list[str], d.pop("sub_roles"))

        units = []
        _units = d.pop("units")
        for units_item_data in _units:
            units_item = ServerUnitUsage.from_dict(units_item_data)

            units.append(units_item)

        supplier = ServerUsageSupplier(d.pop("supplier"))

        source = ServerUsageSource(d.pop("source"))

        agent_expected = d.pop("agent_expected")

        size = d.pop("size")

        label = d.pop("label")

        server_usage = cls(
            box=box,
            role=role,
            status=status,
            problems=problems,
            region=region,
            pool=pool,
            sites=sites,
            site_capacity=site_capacity,
            accepts_deploys=accepts_deploys,
            measured_capacity=measured_capacity,
            measured_binding=measured_binding,
            measured_at=measured_at,
            measured_fresh=measured_fresh,
            effective_capacity=effective_capacity,
            sites_room=sites_room,
            sites_arrivals_7d=sites_arrivals_7d,
            sites_days_to_full=sites_days_to_full,
            disk_used_fraction=disk_used_fraction,
            inode_used_fraction=inode_used_fraction,
            days_to_full=days_to_full,
            memory_total_bytes=memory_total_bytes,
            memory_used_fraction=memory_used_fraction,
            memory_available_low_bytes=memory_available_low_bytes,
            cores=cores,
            cpu_busy_p95_fraction=cpu_busy_p95_fraction,
            sites_fit=sites_fit,
            binding=binding,
            fit_disk=fit_disk,
            fit_ram=fit_ram,
            fit_cpu=fit_cpu,
            fit_measured=fit_measured,
            cpu_busy_fraction=cpu_busy_fraction,
            load15=load15,
            load_per_core=load_per_core,
            seconds_since_report=seconds_since_report,
            filesystems=filesystems,
            group=group,
            sub_roles=sub_roles,
            units=units,
            supplier=supplier,
            source=source,
            agent_expected=agent_expected,
            size=size,
            label=label,
        )

        server_usage.additional_properties = d
        return server_usage

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
