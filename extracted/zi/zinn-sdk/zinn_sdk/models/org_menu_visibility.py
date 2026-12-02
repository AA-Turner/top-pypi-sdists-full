from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.menu_section import MenuSection

T = TypeVar("T", bound="OrgMenuVisibility")


@_attrs_define
class OrgMenuVisibility:
    """
    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hidden_menu_sections (list[MenuSection]):
    """

    org_id: UUID
    hidden_menu_sections: list[MenuSection]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        hidden_menu_sections = []
        for hidden_menu_sections_item_data in self.hidden_menu_sections:
            hidden_menu_sections_item = hidden_menu_sections_item_data.value
            hidden_menu_sections.append(hidden_menu_sections_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "hidden_menu_sections": hidden_menu_sections,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        hidden_menu_sections = []
        _hidden_menu_sections = d.pop("hidden_menu_sections")
        for hidden_menu_sections_item_data in _hidden_menu_sections:
            hidden_menu_sections_item = MenuSection(hidden_menu_sections_item_data)

            hidden_menu_sections.append(hidden_menu_sections_item)

        org_menu_visibility = cls(
            org_id=org_id,
            hidden_menu_sections=hidden_menu_sections,
        )

        org_menu_visibility.additional_properties = d
        return org_menu_visibility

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
