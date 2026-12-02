from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OrderGuestPostSiteResponse201")


@_attrs_define
class OrderGuestPostSiteResponse201:
    """
    Attributes:
        listing_package_id (UUID):
        site_uid (str):
        price_minor (int): Before VAT, in `currency` minor units.
        currency (str):
    """

    listing_package_id: UUID
    site_uid: str
    price_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        listing_package_id = str(self.listing_package_id)

        site_uid = self.site_uid

        price_minor = self.price_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "listing_package_id": listing_package_id,
                "site_uid": site_uid,
                "price_minor": price_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        listing_package_id = UUID(d.pop("listing_package_id"))

        site_uid = d.pop("site_uid")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        order_guest_post_site_response_201 = cls(
            listing_package_id=listing_package_id,
            site_uid=site_uid,
            price_minor=price_minor,
            currency=currency,
        )

        order_guest_post_site_response_201.additional_properties = d
        return order_guest_post_site_response_201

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
