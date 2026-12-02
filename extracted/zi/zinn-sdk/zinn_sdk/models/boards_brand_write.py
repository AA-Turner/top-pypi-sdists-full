from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="BoardsBrandWrite")


@_attrs_define
class BoardsBrandWrite:
    """What a Boards customer may set. ⛔ `panel_hostname` and `sending_domain` are absent deliberately and are refused by
    name if sent — they are agency capabilities.

        Attributes:
            name (str): What your clients call you. Shown on every share link.
            primary_colour (str | Unset): A hex value such as `#2b8a3e`. Empty means use ours.
    """

    name: str
    primary_colour: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        primary_colour = self.primary_colour

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
            }
        )
        if primary_colour is not UNSET:
            field_dict["primary_colour"] = primary_colour

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        primary_colour = d.pop("primary_colour", UNSET)

        boards_brand_write = cls(
            name=name,
            primary_colour=primary_colour,
        )

        boards_brand_write.additional_properties = d
        return boards_brand_write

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
