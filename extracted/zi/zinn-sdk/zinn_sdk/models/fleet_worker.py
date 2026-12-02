from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.fleet_worker_status import FleetWorkerStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="FleetWorker")


@_attrs_define
class FleetWorker:
    """A fleet host. `role`, `cpu_pct`, `mem_pct`, `disk_pct` and `agent_version` come from its latest host report (load
    null when the report is stale or absent, version empty when the box has never reported). `effective_capacity` is the
    ceiling placement uses and is what the admin Workers tab shows against `sites`.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            hostname (str):
            region (str):
            server_type (str): The size this box is declared as, e.g. `cx33`. Blank means no size was declared and
                Terraform's default applies — the absence of an opinion, never a claim that the box is small. `POST
                /v1/admin/fleet/workers/{workerId}/resize` changes it.
            status (FleetWorkerStatus):
            drain (bool): True when the worker is not accepting new sites.
            sites (int): Sites currently placed here.
            capacity (int): The STORED site limit, used only when the measured reading is stale (and then never above
                `measured_capacity`). `POST /v1/admin/fleet/workers/{workerId}/capacity` sets it.
            role (str | Unset): The worker/driver type; empty until the fleet records it.
            measured_capacity (int | None | Unset): The last MEASURED site ceiling (P6b-004); null until the box is
                measured.
            effective_capacity (int | Unset): The ceiling placement uses right now: measured while fresh, else the lower of
                `capacity` and `measured_capacity` (P6b-037).
            cpu_pct (float | None | Unset):
            mem_pct (float | None | Unset):
            disk_pct (float | None | Unset):
            agent_version (str | Unset):
            last_heartbeat_at (datetime.datetime | None | Unset):
            automation_enrolled (bool | Unset): Whether the fleet automation can reach this box at all. A DIFFERENT question
                from `last_converged_at`: enrolment is about the present (has it an address the converge can use?), the
                timestamp is about the past (has it ever run?). A box that is enrolled and has never been converged is invisible
                unless both are shown.
            last_converged_at (datetime.datetime | None | Unset): When the automation last REACHED this box, whatever the
                outcome — stamped before the result is judged, so a repeatedly-failing box shows a recent attempt rather than
                looking untouched. Null means never attempted.
            last_converge_note (str | Unset): What that run did — `ok`, or the outcome class with its return code and
                reason: `broke` (the blueprint ran and left the box mid-change), `refused` (a guard stopped before task one, so
                the box is untouched), `unreached` (the box never answered), `transport` (the controller pod was lost while the
                play ran — the transport failed, the box was not shown broken). They need different remedies and this is where
                they are named.
            last_converge_run_url (str | Unset): The run that produced the note, so the console links to the evidence.
    """

    id: UUID
    hostname: str
    region: str
    server_type: str
    status: FleetWorkerStatus
    drain: bool
    sites: int
    capacity: int
    role: str | Unset = UNSET
    measured_capacity: int | None | Unset = UNSET
    effective_capacity: int | Unset = UNSET
    cpu_pct: float | None | Unset = UNSET
    mem_pct: float | None | Unset = UNSET
    disk_pct: float | None | Unset = UNSET
    agent_version: str | Unset = UNSET
    last_heartbeat_at: datetime.datetime | None | Unset = UNSET
    automation_enrolled: bool | Unset = UNSET
    last_converged_at: datetime.datetime | None | Unset = UNSET
    last_converge_note: str | Unset = UNSET
    last_converge_run_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        hostname = self.hostname

        region = self.region

        server_type = self.server_type

        status = self.status.value

        drain = self.drain

        sites = self.sites

        capacity = self.capacity

        role = self.role

        measured_capacity: int | None | Unset
        if isinstance(self.measured_capacity, Unset):
            measured_capacity = UNSET
        else:
            measured_capacity = self.measured_capacity

        effective_capacity = self.effective_capacity

        cpu_pct: float | None | Unset
        if isinstance(self.cpu_pct, Unset):
            cpu_pct = UNSET
        else:
            cpu_pct = self.cpu_pct

        mem_pct: float | None | Unset
        if isinstance(self.mem_pct, Unset):
            mem_pct = UNSET
        else:
            mem_pct = self.mem_pct

        disk_pct: float | None | Unset
        if isinstance(self.disk_pct, Unset):
            disk_pct = UNSET
        else:
            disk_pct = self.disk_pct

        agent_version = self.agent_version

        last_heartbeat_at: None | str | Unset
        if isinstance(self.last_heartbeat_at, Unset):
            last_heartbeat_at = UNSET
        elif isinstance(self.last_heartbeat_at, datetime.datetime):
            last_heartbeat_at = self.last_heartbeat_at.isoformat()
        else:
            last_heartbeat_at = self.last_heartbeat_at

        automation_enrolled = self.automation_enrolled

        last_converged_at: None | str | Unset
        if isinstance(self.last_converged_at, Unset):
            last_converged_at = UNSET
        elif isinstance(self.last_converged_at, datetime.datetime):
            last_converged_at = self.last_converged_at.isoformat()
        else:
            last_converged_at = self.last_converged_at

        last_converge_note = self.last_converge_note

        last_converge_run_url = self.last_converge_run_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "hostname": hostname,
                "region": region,
                "server_type": server_type,
                "status": status,
                "drain": drain,
                "sites": sites,
                "capacity": capacity,
            }
        )
        if role is not UNSET:
            field_dict["role"] = role
        if measured_capacity is not UNSET:
            field_dict["measured_capacity"] = measured_capacity
        if effective_capacity is not UNSET:
            field_dict["effective_capacity"] = effective_capacity
        if cpu_pct is not UNSET:
            field_dict["cpu_pct"] = cpu_pct
        if mem_pct is not UNSET:
            field_dict["mem_pct"] = mem_pct
        if disk_pct is not UNSET:
            field_dict["disk_pct"] = disk_pct
        if agent_version is not UNSET:
            field_dict["agent_version"] = agent_version
        if last_heartbeat_at is not UNSET:
            field_dict["last_heartbeat_at"] = last_heartbeat_at
        if automation_enrolled is not UNSET:
            field_dict["automation_enrolled"] = automation_enrolled
        if last_converged_at is not UNSET:
            field_dict["last_converged_at"] = last_converged_at
        if last_converge_note is not UNSET:
            field_dict["last_converge_note"] = last_converge_note
        if last_converge_run_url is not UNSET:
            field_dict["last_converge_run_url"] = last_converge_run_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        hostname = d.pop("hostname")

        region = d.pop("region")

        server_type = d.pop("server_type")

        status = FleetWorkerStatus(d.pop("status"))

        drain = d.pop("drain")

        sites = d.pop("sites")

        capacity = d.pop("capacity")

        role = d.pop("role", UNSET)

        def _parse_measured_capacity(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        measured_capacity = _parse_measured_capacity(d.pop("measured_capacity", UNSET))

        effective_capacity = d.pop("effective_capacity", UNSET)

        def _parse_cpu_pct(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        cpu_pct = _parse_cpu_pct(d.pop("cpu_pct", UNSET))

        def _parse_mem_pct(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        mem_pct = _parse_mem_pct(d.pop("mem_pct", UNSET))

        def _parse_disk_pct(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        disk_pct = _parse_disk_pct(d.pop("disk_pct", UNSET))

        agent_version = d.pop("agent_version", UNSET)

        def _parse_last_heartbeat_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_heartbeat_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_heartbeat_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_heartbeat_at = _parse_last_heartbeat_at(d.pop("last_heartbeat_at", UNSET))

        automation_enrolled = d.pop("automation_enrolled", UNSET)

        def _parse_last_converged_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_converged_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_converged_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_converged_at = _parse_last_converged_at(d.pop("last_converged_at", UNSET))

        last_converge_note = d.pop("last_converge_note", UNSET)

        last_converge_run_url = d.pop("last_converge_run_url", UNSET)

        fleet_worker = cls(
            id=id,
            hostname=hostname,
            region=region,
            server_type=server_type,
            status=status,
            drain=drain,
            sites=sites,
            capacity=capacity,
            role=role,
            measured_capacity=measured_capacity,
            effective_capacity=effective_capacity,
            cpu_pct=cpu_pct,
            mem_pct=mem_pct,
            disk_pct=disk_pct,
            agent_version=agent_version,
            last_heartbeat_at=last_heartbeat_at,
            automation_enrolled=automation_enrolled,
            last_converged_at=last_converged_at,
            last_converge_note=last_converge_note,
            last_converge_run_url=last_converge_run_url,
        )

        fleet_worker.additional_properties = d
        return fleet_worker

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
