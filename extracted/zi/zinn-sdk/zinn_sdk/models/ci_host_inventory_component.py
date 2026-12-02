from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CiHostInventoryComponent")


@_attrs_define
class CiHostInventoryComponent:
    """
    Attributes:
        component (str): The bounded family — `os`, `kernel`, `k3s`, `litespeed`, `alt_php`, `imunify`, `kernelcare`,
            `image`, `mariadb`. A family this platform does not model is counted as rejected and reported, never silently
            dropped. Example: kernel.
        name (str): ⛔ The stable identifier within the family, never the version — `(host, component, name)` is the
            unique key, so a name carrying the version would insert a new row on every upgrade instead of moving the
            existing one. Example: kernel.
        installed_version (str):  Example: 7.0.0-30.30.
        available_version (str | Unset): What the host's OWN repositories offer, in the SAME format as
            `installed_version` — comparison is a deliberate string inequality, so a package version beside a `uname`
            release would render the box as permanently behind. Example: 7.0.0-31.31.
    """

    component: str
    name: str
    installed_version: str
    available_version: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        component = self.component

        name = self.name

        installed_version = self.installed_version

        available_version = self.available_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "component": component,
                "name": name,
                "installed_version": installed_version,
            }
        )
        if available_version is not UNSET:
            field_dict["available_version"] = available_version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        component = d.pop("component")

        name = d.pop("name")

        installed_version = d.pop("installed_version")

        available_version = d.pop("available_version", UNSET)

        ci_host_inventory_component = cls(
            component=component,
            name=name,
            installed_version=installed_version,
            available_version=available_version,
        )

        ci_host_inventory_component.additional_properties = d
        return ci_host_inventory_component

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
