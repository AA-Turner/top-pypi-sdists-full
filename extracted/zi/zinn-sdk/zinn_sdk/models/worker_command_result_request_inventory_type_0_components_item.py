from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="WorkerCommandResultRequestInventoryType0ComponentsItem")


@_attrs_define
class WorkerCommandResultRequestInventoryType0ComponentsItem:
    """
    Attributes:
        component (str): The family — os, kernel, k3s, litespeed, alt_php, imunify, kernelcare, image, mariadb.
        name (str):
        installed_version (str | Unset): Dotted and exact, read from the package manager — never derived from a
            directory name, where `php810` is both 8.10 and 81.0 (docs/72 D15333).
        available_version (str | Unset):
    """

    component: str
    name: str
    installed_version: str | Unset = UNSET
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
            }
        )
        if installed_version is not UNSET:
            field_dict["installed_version"] = installed_version
        if available_version is not UNSET:
            field_dict["available_version"] = available_version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        component = d.pop("component")

        name = d.pop("name")

        installed_version = d.pop("installed_version", UNSET)

        available_version = d.pop("available_version", UNSET)

        worker_command_result_request_inventory_type_0_components_item = cls(
            component=component,
            name=name,
            installed_version=installed_version,
            available_version=available_version,
        )

        worker_command_result_request_inventory_type_0_components_item.additional_properties = d
        return worker_command_result_request_inventory_type_0_components_item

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
