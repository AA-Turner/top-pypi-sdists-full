from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ApplicationExtension")


@_attrs_define
class ApplicationExtension:
    """
    Attributes:
        id (str):
        name (str):
        type_ (str): The app's own kind (component, module, plugin, template, ...).
        version (None | str):
        enabled (bool):
        update_available (None | str): The newer version the app knows of, or null.
        removable (bool): False for core extensions; the panel never offers their removal.
    """

    id: str
    name: str
    type_: str
    version: None | str
    enabled: bool
    update_available: None | str
    removable: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        type_ = self.type_

        version: None | str
        version = self.version

        enabled = self.enabled

        update_available: None | str
        update_available = self.update_available

        removable = self.removable

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "type": type_,
                "version": version,
                "enabled": enabled,
                "update_available": update_available,
                "removable": removable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        type_ = d.pop("type")

        def _parse_version(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        version = _parse_version(d.pop("version"))

        enabled = d.pop("enabled")

        def _parse_update_available(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        update_available = _parse_update_available(d.pop("update_available"))

        removable = d.pop("removable")

        application_extension = cls(
            id=id,
            name=name,
            type_=type_,
            version=version,
            enabled=enabled,
            update_available=update_available,
            removable=removable,
        )

        application_extension.additional_properties = d
        return application_extension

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
