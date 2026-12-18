from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_loyalty_premium_items_item import SeoLoyaltyPremiumItemsItem


T = TypeVar("T", bound="SeoLoyaltyPremium")


@_attrs_define
class SeoLoyaltyPremium:
    """
    Attributes:
        brand_id (UUID):
        brand_name (str):
        items (list[SeoLoyaltyPremiumItemsItem]):
    """

    brand_id: UUID
    brand_name: str
    items: list[SeoLoyaltyPremiumItemsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brand_id = str(self.brand_id)

        brand_name = self.brand_name

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "brand_id": brand_id,
                "brand_name": brand_name,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_loyalty_premium_items_item import SeoLoyaltyPremiumItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        brand_id = UUID(d.pop("brand_id"))

        brand_name = d.pop("brand_name")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = SeoLoyaltyPremiumItemsItem.from_dict(items_item_data)

            items.append(items_item)

        seo_loyalty_premium = cls(
            brand_id=brand_id,
            brand_name=brand_name,
            items=items,
        )

        seo_loyalty_premium.additional_properties = d
        return seo_loyalty_premium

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
