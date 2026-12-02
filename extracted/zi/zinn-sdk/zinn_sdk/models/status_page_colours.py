from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="StatusPageColours")


@_attrs_define
class StatusPageColours:
    """Hex colours (#rrggbb). Text and background pairs need 4.5:1 contrast; brand needs 3:1 on the background.

    Attributes:
        brand (str | Unset):
        background (str | Unset):
        text (str | Unset):
        dark_background (str | Unset):
        dark_text (str | Unset):
    """

    brand: str | Unset = UNSET
    background: str | Unset = UNSET
    text: str | Unset = UNSET
    dark_background: str | Unset = UNSET
    dark_text: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brand = self.brand

        background = self.background

        text = self.text

        dark_background = self.dark_background

        dark_text = self.dark_text

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if brand is not UNSET:
            field_dict["brand"] = brand
        if background is not UNSET:
            field_dict["background"] = background
        if text is not UNSET:
            field_dict["text"] = text
        if dark_background is not UNSET:
            field_dict["dark_background"] = dark_background
        if dark_text is not UNSET:
            field_dict["dark_text"] = dark_text

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        brand = d.pop("brand", UNSET)

        background = d.pop("background", UNSET)

        text = d.pop("text", UNSET)

        dark_background = d.pop("dark_background", UNSET)

        dark_text = d.pop("dark_text", UNSET)

        status_page_colours = cls(
            brand=brand,
            background=background,
            text=text,
            dark_background=dark_background,
            dark_text=dark_text,
        )

        status_page_colours.additional_properties = d
        return status_page_colours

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
