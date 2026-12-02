from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="FleetPendingUpdate")


@_attrs_define
class FleetPendingUpdate:
    """One thing a box could install and has not.

    Attributes:
        component (str):
        installed (str): Empty is meaningful — the box does not have this package at all, so it is an INSTALL rather
            than an upgrade. Never rendered as the available version.
        available (str):
    """

    component: str
    installed: str
    available: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        component = self.component

        installed = self.installed

        available = self.available

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "component": component,
                "installed": installed,
                "available": available,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        component = d.pop("component")

        installed = d.pop("installed")

        available = d.pop("available")

        fleet_pending_update = cls(
            component=component,
            installed=installed,
            available=available,
        )

        fleet_pending_update.additional_properties = d
        return fleet_pending_update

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
