from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_storefront_layout import MarketplaceStorefrontLayout
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceVerticalUpdate")


@_attrs_define
class MarketplaceVerticalUpdate:
    """Any subset except the key, which is permanent.

    Attributes:
        name (str | Unset):
        tagline (str | Unset):
        position (int | Unset):
        storefront_layout (MarketplaceStorefrontLayout | Unset): How a vertical's results are laid out on the public
            storefront. Owner instruction 2026-08-08: *"layouts suited to what is sold — a guest post is a list/table, not a
            product card."* A column on the vertical rather than a constant in the frontend, so adding a vertical stays
            admin data entry (docs/83 §2).
        archived (bool | Unset):
    """

    name: str | Unset = UNSET
    tagline: str | Unset = UNSET
    position: int | Unset = UNSET
    storefront_layout: MarketplaceStorefrontLayout | Unset = UNSET
    archived: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        tagline = self.tagline

        position = self.position

        storefront_layout: str | Unset = UNSET
        if not isinstance(self.storefront_layout, Unset):
            storefront_layout = self.storefront_layout.value

        archived = self.archived

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if tagline is not UNSET:
            field_dict["tagline"] = tagline
        if position is not UNSET:
            field_dict["position"] = position
        if storefront_layout is not UNSET:
            field_dict["storefront_layout"] = storefront_layout
        if archived is not UNSET:
            field_dict["archived"] = archived

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        tagline = d.pop("tagline", UNSET)

        position = d.pop("position", UNSET)

        _storefront_layout = d.pop("storefront_layout", UNSET)
        storefront_layout: MarketplaceStorefrontLayout | Unset
        if isinstance(_storefront_layout, Unset):
            storefront_layout = UNSET
        else:
            storefront_layout = MarketplaceStorefrontLayout(_storefront_layout)

        archived = d.pop("archived", UNSET)

        marketplace_vertical_update = cls(
            name=name,
            tagline=tagline,
            position=position,
            storefront_layout=storefront_layout,
            archived=archived,
        )

        marketplace_vertical_update.additional_properties = d
        return marketplace_vertical_update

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
