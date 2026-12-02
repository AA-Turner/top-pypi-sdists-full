from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ServerCapacityThresholds")


@_attrs_define
class ServerCapacityThresholds:
    """
    Attributes:
        disk_watch_fraction (float):
        disk_warn_fraction (float):
        disk_critical_fraction (float):
        inode_warn_fraction (float):
        days_to_full_warn (float):
        days_to_full_critical (float):
        memory_warn_fraction (float):
        cpu_warn_fraction (float):
        load_per_core_warn (float):
        stale_seconds (float):
    """

    disk_watch_fraction: float
    disk_warn_fraction: float
    disk_critical_fraction: float
    inode_warn_fraction: float
    days_to_full_warn: float
    days_to_full_critical: float
    memory_warn_fraction: float
    cpu_warn_fraction: float
    load_per_core_warn: float
    stale_seconds: float
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        disk_watch_fraction = self.disk_watch_fraction

        disk_warn_fraction = self.disk_warn_fraction

        disk_critical_fraction = self.disk_critical_fraction

        inode_warn_fraction = self.inode_warn_fraction

        days_to_full_warn = self.days_to_full_warn

        days_to_full_critical = self.days_to_full_critical

        memory_warn_fraction = self.memory_warn_fraction

        cpu_warn_fraction = self.cpu_warn_fraction

        load_per_core_warn = self.load_per_core_warn

        stale_seconds = self.stale_seconds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "disk_watch_fraction": disk_watch_fraction,
                "disk_warn_fraction": disk_warn_fraction,
                "disk_critical_fraction": disk_critical_fraction,
                "inode_warn_fraction": inode_warn_fraction,
                "days_to_full_warn": days_to_full_warn,
                "days_to_full_critical": days_to_full_critical,
                "memory_warn_fraction": memory_warn_fraction,
                "cpu_warn_fraction": cpu_warn_fraction,
                "load_per_core_warn": load_per_core_warn,
                "stale_seconds": stale_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        disk_watch_fraction = d.pop("disk_watch_fraction")

        disk_warn_fraction = d.pop("disk_warn_fraction")

        disk_critical_fraction = d.pop("disk_critical_fraction")

        inode_warn_fraction = d.pop("inode_warn_fraction")

        days_to_full_warn = d.pop("days_to_full_warn")

        days_to_full_critical = d.pop("days_to_full_critical")

        memory_warn_fraction = d.pop("memory_warn_fraction")

        cpu_warn_fraction = d.pop("cpu_warn_fraction")

        load_per_core_warn = d.pop("load_per_core_warn")

        stale_seconds = d.pop("stale_seconds")

        server_capacity_thresholds = cls(
            disk_watch_fraction=disk_watch_fraction,
            disk_warn_fraction=disk_warn_fraction,
            disk_critical_fraction=disk_critical_fraction,
            inode_warn_fraction=inode_warn_fraction,
            days_to_full_warn=days_to_full_warn,
            days_to_full_critical=days_to_full_critical,
            memory_warn_fraction=memory_warn_fraction,
            cpu_warn_fraction=cpu_warn_fraction,
            load_per_core_warn=load_per_core_warn,
            stale_seconds=stale_seconds,
        )

        server_capacity_thresholds.additional_properties = d
        return server_capacity_thresholds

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
