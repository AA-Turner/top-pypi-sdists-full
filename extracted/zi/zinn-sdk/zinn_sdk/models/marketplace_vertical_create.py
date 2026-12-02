from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_storefront_layout import MarketplaceStorefrontLayout
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceVerticalCreate")


@_attrs_define
class MarketplaceVerticalCreate:
    """
    Attributes:
        key (str):  Example: guest_posts.
        name (str):  Example: Guest posts.
        tagline (str | Unset):
        position (int | Unset):
        storefront_layout (MarketplaceStorefrontLayout | Unset): How a vertical's results are laid out on the public
            storefront. Owner instruction 2026-08-08: *"layouts suited to what is sold — a guest post is a list/table, not a
            product card."* A column on the vertical rather than a constant in the frontend, so adding a vertical stays
            admin data entry (docs/83 §2).
    """

    key: str
    name: str
    tagline: str | Unset = UNSET
    position: int | Unset = UNSET
    storefront_layout: MarketplaceStorefrontLayout | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        name = self.name

        tagline = self.tagline

        position = self.position

        storefront_layout: str | Unset = UNSET
        if not isinstance(self.storefront_layout, Unset):
            storefront_layout = self.storefront_layout.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "name": name,
            }
        )
        if tagline is not UNSET:
            field_dict["tagline"] = tagline
        if position is not UNSET:
            field_dict["position"] = position
        if storefront_layout is not UNSET:
            field_dict["storefront_layout"] = storefront_layout

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        name = d.pop("name")

        tagline = d.pop("tagline", UNSET)

        position = d.pop("position", UNSET)

        _storefront_layout = d.pop("storefront_layout", UNSET)
        storefront_layout: MarketplaceStorefrontLayout | Unset
        if isinstance(_storefront_layout, Unset):
            storefront_layout = UNSET
        else:
            storefront_layout = MarketplaceStorefrontLayout(_storefront_layout)

        marketplace_vertical_create = cls(
            key=key,
            name=name,
            tagline=tagline,
            position=position,
            storefront_layout=storefront_layout,
        )

        marketplace_vertical_create.additional_properties = d
        return marketplace_vertical_create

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
