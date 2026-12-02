from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceImageUpdate")


@_attrs_define
class MarketplaceImageUpdate:
    """
    Attributes:
        alt (str | Unset):
        position (int | Unset):
        is_cover (bool | Unset): Only `true` is meaningful — a listing always has exactly one cover.
    """

    alt: str | Unset = UNSET
    position: int | Unset = UNSET
    is_cover: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        alt = self.alt

        position = self.position

        is_cover = self.is_cover

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if alt is not UNSET:
            field_dict["alt"] = alt
        if position is not UNSET:
            field_dict["position"] = position
        if is_cover is not UNSET:
            field_dict["is_cover"] = is_cover

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        alt = d.pop("alt", UNSET)

        position = d.pop("position", UNSET)

        is_cover = d.pop("is_cover", UNSET)

        marketplace_image_update = cls(
            alt=alt,
            position=position,
            is_cover=is_cover,
        )

        marketplace_image_update.additional_properties = d
        return marketplace_image_update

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
