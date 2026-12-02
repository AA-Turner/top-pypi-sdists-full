from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="QuoteMarketplaceProjectBody")


@_attrs_define
class QuoteMarketplaceProjectBody:
    """
    Attributes:
        listing_id (UUID):
        price_minor (int):
        delivery_days (int):
        message (str):
    """

    listing_id: UUID
    price_minor: int
    delivery_days: int
    message: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        listing_id = str(self.listing_id)

        price_minor = self.price_minor

        delivery_days = self.delivery_days

        message = self.message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "listing_id": listing_id,
                "price_minor": price_minor,
                "delivery_days": delivery_days,
                "message": message,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        listing_id = UUID(d.pop("listing_id"))

        price_minor = d.pop("price_minor")

        delivery_days = d.pop("delivery_days")

        message = d.pop("message")

        quote_marketplace_project_body = cls(
            listing_id=listing_id,
            price_minor=price_minor,
            delivery_days=delivery_days,
            message=message,
        )

        quote_marketplace_project_body.additional_properties = d
        return quote_marketplace_project_body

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
