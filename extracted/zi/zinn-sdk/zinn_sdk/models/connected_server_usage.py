from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectedServerUsage")


@_attrs_define
class ConnectedServerUsage:
    """The newest usage reading a connected server's reporter sent (DAY-0780). Only the keys it sent, each a non-negative
    number; empty for a reporter installed before usage existed.

        Attributes:
            load1 (float | Unset): One-minute load average.
            cpus (int | Unset):
            mem_total_kb (int | Unset):
            mem_available_kb (int | Unset):
            disk_total_kb (int | Unset): Size of the root filesystem.
            disk_used_kb (int | Unset):
            uptime_seconds (int | Unset):
    """

    load1: float | Unset = UNSET
    cpus: int | Unset = UNSET
    mem_total_kb: int | Unset = UNSET
    mem_available_kb: int | Unset = UNSET
    disk_total_kb: int | Unset = UNSET
    disk_used_kb: int | Unset = UNSET
    uptime_seconds: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        load1 = self.load1

        cpus = self.cpus

        mem_total_kb = self.mem_total_kb

        mem_available_kb = self.mem_available_kb

        disk_total_kb = self.disk_total_kb

        disk_used_kb = self.disk_used_kb

        uptime_seconds = self.uptime_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if load1 is not UNSET:
            field_dict["load1"] = load1
        if cpus is not UNSET:
            field_dict["cpus"] = cpus
        if mem_total_kb is not UNSET:
            field_dict["mem_total_kb"] = mem_total_kb
        if mem_available_kb is not UNSET:
            field_dict["mem_available_kb"] = mem_available_kb
        if disk_total_kb is not UNSET:
            field_dict["disk_total_kb"] = disk_total_kb
        if disk_used_kb is not UNSET:
            field_dict["disk_used_kb"] = disk_used_kb
        if uptime_seconds is not UNSET:
            field_dict["uptime_seconds"] = uptime_seconds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        load1 = d.pop("load1", UNSET)

        cpus = d.pop("cpus", UNSET)

        mem_total_kb = d.pop("mem_total_kb", UNSET)

        mem_available_kb = d.pop("mem_available_kb", UNSET)

        disk_total_kb = d.pop("disk_total_kb", UNSET)

        disk_used_kb = d.pop("disk_used_kb", UNSET)

        uptime_seconds = d.pop("uptime_seconds", UNSET)

        connected_server_usage = cls(
            load1=load1,
            cpus=cpus,
            mem_total_kb=mem_total_kb,
            mem_available_kb=mem_available_kb,
            disk_total_kb=disk_total_kb,
            disk_used_kb=disk_used_kb,
            uptime_seconds=uptime_seconds,
        )

        return connected_server_usage
