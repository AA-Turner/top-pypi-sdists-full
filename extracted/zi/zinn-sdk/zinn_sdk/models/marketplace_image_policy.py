from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MarketplaceImagePolicy")


@_attrs_define
class MarketplaceImagePolicy:
    """The effective limits — the listing type's, merged over the platform defaults.

    Attributes:
        max_count (int):
        min_width (int):
        min_height (int):
        max_bytes (int):
        aspect_ratios (list[str]): e.g. ["16:9", "4:3"]. Empty means any shape.
    """

    max_count: int
    min_width: int
    min_height: int
    max_bytes: int
    aspect_ratios: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        max_count = self.max_count

        min_width = self.min_width

        min_height = self.min_height

        max_bytes = self.max_bytes

        aspect_ratios = self.aspect_ratios

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "max_count": max_count,
                "min_width": min_width,
                "min_height": min_height,
                "max_bytes": max_bytes,
                "aspect_ratios": aspect_ratios,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        max_count = d.pop("max_count")

        min_width = d.pop("min_width")

        min_height = d.pop("min_height")

        max_bytes = d.pop("max_bytes")

        aspect_ratios = cast(list[str], d.pop("aspect_ratios"))

        marketplace_image_policy = cls(
            max_count=max_count,
            min_width=min_width,
            min_height=min_height,
            max_bytes=max_bytes,
            aspect_ratios=aspect_ratios,
        )

        marketplace_image_policy.additional_properties = d
        return marketplace_image_policy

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
