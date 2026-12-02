from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoOfferListingsListingsItemPackagesItem")


@_attrs_define
class SeoOfferListingsListingsItemPackagesItem:
    """
    Attributes:
        id (UUID):
        name (str):
        price_minor (int):
        delivery_days (int):
    """

    id: UUID
    name: str
    price_minor: int
    delivery_days: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        price_minor = self.price_minor

        delivery_days = self.delivery_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "price_minor": price_minor,
                "delivery_days": delivery_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        price_minor = d.pop("price_minor")

        delivery_days = d.pop("delivery_days")

        seo_offer_listings_listings_item_packages_item = cls(
            id=id,
            name=name,
            price_minor=price_minor,
            delivery_days=delivery_days,
        )

        seo_offer_listings_listings_item_packages_item.additional_properties = d
        return seo_offer_listings_listings_item_packages_item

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
