from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.menu_section import MenuSection

T = TypeVar("T", bound="OrgMenuVisibilityUpdate")


@_attrs_define
class OrgMenuVisibilityUpdate:
    """
    Attributes:
        hidden_menu_sections (list[MenuSection]):
        reason (str): Why this org's menu differs from the normal one. Kept in the audit log.
    """

    hidden_menu_sections: list[MenuSection]
    reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hidden_menu_sections = []
        for hidden_menu_sections_item_data in self.hidden_menu_sections:
            hidden_menu_sections_item = hidden_menu_sections_item_data.value
            hidden_menu_sections.append(hidden_menu_sections_item)

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hidden_menu_sections": hidden_menu_sections,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hidden_menu_sections = []
        _hidden_menu_sections = d.pop("hidden_menu_sections")
        for hidden_menu_sections_item_data in _hidden_menu_sections:
            hidden_menu_sections_item = MenuSection(hidden_menu_sections_item_data)

            hidden_menu_sections.append(hidden_menu_sections_item)

        reason = d.pop("reason")

        org_menu_visibility_update = cls(
            hidden_menu_sections=hidden_menu_sections,
            reason=reason,
        )

        org_menu_visibility_update.additional_properties = d
        return org_menu_visibility_update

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
