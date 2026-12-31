from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="WordPressComponentCount")


@_attrs_define
class WordPressComponentCount:
    """One plugin or theme, counted over every site that has it.

    Attributes:
        name (str): The folder name WordPress knows it by.
        installed_on (int): Sites that have it.
        active_on (int): Sites where it is switched on.
        updatable_on (int): Sites where an update is waiting.
        versions (list[str]): The versions found, newest first.
    """

    name: str
    installed_on: int
    active_on: int
    updatable_on: int
    versions: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        installed_on = self.installed_on

        active_on = self.active_on

        updatable_on = self.updatable_on

        versions = self.versions

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "installed_on": installed_on,
                "active_on": active_on,
                "updatable_on": updatable_on,
                "versions": versions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        installed_on = d.pop("installed_on")

        active_on = d.pop("active_on")

        updatable_on = d.pop("updatable_on")

        versions = cast(list[str], d.pop("versions"))

        word_press_component_count = cls(
            name=name,
            installed_on=installed_on,
            active_on=active_on,
            updatable_on=updatable_on,
            versions=versions,
        )

        word_press_component_count.additional_properties = d
        return word_press_component_count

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
