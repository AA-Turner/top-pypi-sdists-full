from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PanelAccessGroup")


@_attrs_define
class PanelAccessGroup:
    """One identity-provider group the panel-access policy may name.

    Attributes:
        id (str): The realm's opaque group id — a stable key for the picker, not the stored value. Example:
            4f0a1c9e-2b7d-4f3a-9c11-2f2d3a4b5c6d.
        name (str): The group's leaf label. Example: billing-finance.
        path (str): The full group path. **This is the value stored in `PanelAccess.allowed_groups`** and what the
            identity provider matches on. Example: /staff/billing-finance.
    """

    id: str
    name: str
    path: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        path = self.path

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "path": path,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        path = d.pop("path")

        panel_access_group = cls(
            id=id,
            name=name,
            path=path,
        )

        panel_access_group.additional_properties = d
        return panel_access_group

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
