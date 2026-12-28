from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ContainerFreeDatabaseLimits")


@_attrs_define
class ContainerFreeDatabaseLimits:
    """What a free database gives, the same for everybody.

    Attributes:
        size_bytes (int):
        memory_mb (int):
        cpu_milli (int): Thousandths of a processor core.
        connections (int):
        copy_days (int): How long each daily copy is kept.
    """

    size_bytes: int
    memory_mb: int
    cpu_milli: int
    connections: int
    copy_days: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        size_bytes = self.size_bytes

        memory_mb = self.memory_mb

        cpu_milli = self.cpu_milli

        connections = self.connections

        copy_days = self.copy_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "size_bytes": size_bytes,
                "memory_mb": memory_mb,
                "cpu_milli": cpu_milli,
                "connections": connections,
                "copy_days": copy_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        size_bytes = d.pop("size_bytes")

        memory_mb = d.pop("memory_mb")

        cpu_milli = d.pop("cpu_milli")

        connections = d.pop("connections")

        copy_days = d.pop("copy_days")

        container_free_database_limits = cls(
            size_bytes=size_bytes,
            memory_mb=memory_mb,
            cpu_milli=cpu_milli,
            connections=connections,
            copy_days=copy_days,
        )

        container_free_database_limits.additional_properties = d
        return container_free_database_limits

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
