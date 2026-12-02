from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_storefront_layout import MarketplaceStorefrontLayout
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceSearchResultMarketplace")


@_attrs_define
class MarketplaceSearchResultMarketplace:
    """
    Attributes:
        key (str):
        name (str):
        storefront_layout (MarketplaceStorefrontLayout): How a vertical's results are laid out on the public storefront.
            Owner instruction 2026-08-08: *"layouts suited to what is sold — a guest post is a list/table, not a product
            card."* A column on the vertical rather than a constant in the frontend, so adding a vertical stays admin data
            entry (docs/83 §2).
        tagline (str | Unset): The operator's one-line description of the vertical. May be empty.
    """

    key: str
    name: str
    storefront_layout: MarketplaceStorefrontLayout
    tagline: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        name = self.name

        storefront_layout = self.storefront_layout.value

        tagline = self.tagline

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "name": name,
                "storefront_layout": storefront_layout,
            }
        )
        if tagline is not UNSET:
            field_dict["tagline"] = tagline

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        name = d.pop("name")

        storefront_layout = MarketplaceStorefrontLayout(d.pop("storefront_layout"))

        tagline = d.pop("tagline", UNSET)

        marketplace_search_result_marketplace = cls(
            key=key,
            name=name,
            storefront_layout=storefront_layout,
            tagline=tagline,
        )

        marketplace_search_result_marketplace.additional_properties = d
        return marketplace_search_result_marketplace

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
