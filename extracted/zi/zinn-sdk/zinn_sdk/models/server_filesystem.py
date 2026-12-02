from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ServerFilesystem")


@_attrs_define
class ServerFilesystem:
    """
    Attributes:
        mountpoint (str):
        size_bytes (int):
        avail_bytes (int):
        used_fraction (float):
        inode_used_fraction (float):
        growth_bytes_per_day (float | None): Bytes per day it is filling by (negative = freeing); null = not enough
            history.
        days_to_full (float | None):
    """

    mountpoint: str
    size_bytes: int
    avail_bytes: int
    used_fraction: float
    inode_used_fraction: float
    growth_bytes_per_day: float | None
    days_to_full: float | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mountpoint = self.mountpoint

        size_bytes = self.size_bytes

        avail_bytes = self.avail_bytes

        used_fraction = self.used_fraction

        inode_used_fraction = self.inode_used_fraction

        growth_bytes_per_day: float | None
        growth_bytes_per_day = self.growth_bytes_per_day

        days_to_full: float | None
        days_to_full = self.days_to_full

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mountpoint": mountpoint,
                "size_bytes": size_bytes,
                "avail_bytes": avail_bytes,
                "used_fraction": used_fraction,
                "inode_used_fraction": inode_used_fraction,
                "growth_bytes_per_day": growth_bytes_per_day,
                "days_to_full": days_to_full,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mountpoint = d.pop("mountpoint")

        size_bytes = d.pop("size_bytes")

        avail_bytes = d.pop("avail_bytes")

        used_fraction = d.pop("used_fraction")

        inode_used_fraction = d.pop("inode_used_fraction")

        def _parse_growth_bytes_per_day(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        growth_bytes_per_day = _parse_growth_bytes_per_day(d.pop("growth_bytes_per_day"))

        def _parse_days_to_full(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        days_to_full = _parse_days_to_full(d.pop("days_to_full"))

        server_filesystem = cls(
            mountpoint=mountpoint,
            size_bytes=size_bytes,
            avail_bytes=avail_bytes,
            used_fraction=used_fraction,
            inode_used_fraction=inode_used_fraction,
            growth_bytes_per_day=growth_bytes_per_day,
            days_to_full=days_to_full,
        )

        server_filesystem.additional_properties = d
        return server_filesystem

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
