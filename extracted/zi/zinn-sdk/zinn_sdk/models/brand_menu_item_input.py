from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.brand_menu_item_input_visibility import BrandMenuItemInputVisibility
from ..types import UNSET, Unset

T = TypeVar("T", bound="BrandMenuItemInput")


@_attrs_define
class BrandMenuItemInput:
    """
    Attributes:
        label (str):
        url (str):
        icon (str | Unset):
        position (int | Unset):
        new_tab (bool | Unset):
        visibility (BrandMenuItemInputVisibility | Unset):
    """

    label: str
    url: str
    icon: str | Unset = UNSET
    position: int | Unset = UNSET
    new_tab: bool | Unset = UNSET
    visibility: BrandMenuItemInputVisibility | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        url = self.url

        icon = self.icon

        position = self.position

        new_tab = self.new_tab

        visibility: str | Unset = UNSET
        if not isinstance(self.visibility, Unset):
            visibility = self.visibility.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label": label,
                "url": url,
            }
        )
        if icon is not UNSET:
            field_dict["icon"] = icon
        if position is not UNSET:
            field_dict["position"] = position
        if new_tab is not UNSET:
            field_dict["new_tab"] = new_tab
        if visibility is not UNSET:
            field_dict["visibility"] = visibility

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        label = d.pop("label")

        url = d.pop("url")

        icon = d.pop("icon", UNSET)

        position = d.pop("position", UNSET)

        new_tab = d.pop("new_tab", UNSET)

        _visibility = d.pop("visibility", UNSET)
        visibility: BrandMenuItemInputVisibility | Unset
        if isinstance(_visibility, Unset):
            visibility = UNSET
        else:
            visibility = BrandMenuItemInputVisibility(_visibility)

        brand_menu_item_input = cls(
            label=label,
            url=url,
            icon=icon,
            position=position,
            new_tab=new_tab,
            visibility=visibility,
        )

        brand_menu_item_input.additional_properties = d
        return brand_menu_item_input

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
