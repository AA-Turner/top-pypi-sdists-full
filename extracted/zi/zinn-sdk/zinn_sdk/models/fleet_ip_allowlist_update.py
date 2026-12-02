from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="FleetIpAllowlistUpdate")


@_attrs_define
class FleetIpAllowlistUpdate:
    """The PUT body — just the ranges. Separate from `FleetIpAllowlist` because the response carries `synced_at` /
    `sync_error` / `never_applied`, which are the engine's to report and would be nonsense for a client to send.

        Attributes:
            allowed_cidrs (list[str]):
    """

    allowed_cidrs: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        allowed_cidrs = self.allowed_cidrs

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "allowed_cidrs": allowed_cidrs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        allowed_cidrs = cast(list[str], d.pop("allowed_cidrs"))

        fleet_ip_allowlist_update = cls(
            allowed_cidrs=allowed_cidrs,
        )

        fleet_ip_allowlist_update.additional_properties = d
        return fleet_ip_allowlist_update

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
