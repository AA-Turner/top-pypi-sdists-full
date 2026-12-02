from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminPhpFleetHandler")


@_attrs_define
class AdminPhpFleetHandler:
    """One PHP family the fleet reports installed. May be a family the catalog does NOT carry — this list is what the "add
    a version" picker offers.

        Attributes:
            version (str):  Example: 8.3.
            installed_on (int): Worker hosts reporting this family.
    """

    version: str
    installed_on: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        installed_on = self.installed_on

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "installed_on": installed_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version")

        installed_on = d.pop("installed_on")

        admin_php_fleet_handler = cls(
            version=version,
            installed_on=installed_on,
        )

        admin_php_fleet_handler.additional_properties = d
        return admin_php_fleet_handler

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
