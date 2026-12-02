from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeServerCapacity")


@_attrs_define
class ComputeServerCapacity:
    """A live reading of the server's room. A `null` number is a reading we could not take; `refusal` is `null` when
    another site fits, otherwise the refusal code.

        Attributes:
            disk_used_percent (int | None):
            disk_total_gb (int | None):
            ram_free_mb (int | None):
            ram_total_mb (int | None):
            refusal (None | str):
    """

    disk_used_percent: int | None
    disk_total_gb: int | None
    ram_free_mb: int | None
    ram_total_mb: int | None
    refusal: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        disk_used_percent: int | None
        disk_used_percent = self.disk_used_percent

        disk_total_gb: int | None
        disk_total_gb = self.disk_total_gb

        ram_free_mb: int | None
        ram_free_mb = self.ram_free_mb

        ram_total_mb: int | None
        ram_total_mb = self.ram_total_mb

        refusal: None | str
        refusal = self.refusal

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "disk_used_percent": disk_used_percent,
                "disk_total_gb": disk_total_gb,
                "ram_free_mb": ram_free_mb,
                "ram_total_mb": ram_total_mb,
                "refusal": refusal,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_disk_used_percent(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_used_percent = _parse_disk_used_percent(d.pop("disk_used_percent"))

        def _parse_disk_total_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_total_gb = _parse_disk_total_gb(d.pop("disk_total_gb"))

        def _parse_ram_free_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ram_free_mb = _parse_ram_free_mb(d.pop("ram_free_mb"))

        def _parse_ram_total_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ram_total_mb = _parse_ram_total_mb(d.pop("ram_total_mb"))

        def _parse_refusal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal = _parse_refusal(d.pop("refusal"))

        compute_server_capacity = cls(
            disk_used_percent=disk_used_percent,
            disk_total_gb=disk_total_gb,
            ram_free_mb=ram_free_mb,
            ram_total_mb=ram_total_mb,
            refusal=refusal,
        )

        compute_server_capacity.additional_properties = d
        return compute_server_capacity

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
