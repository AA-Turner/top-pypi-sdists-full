from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_offer_listings_currency import SeoOfferListingsCurrency

if TYPE_CHECKING:
    from ..models.seo_offer_listings_listings_item import SeoOfferListingsListingsItem


T = TypeVar("T", bound="SeoOfferListings")


@_attrs_define
class SeoOfferListings:
    """
    Attributes:
        currency (SeoOfferListingsCurrency):
        listings (list[SeoOfferListingsListingsItem]):
    """

    currency: SeoOfferListingsCurrency
    listings: list[SeoOfferListingsListingsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency.value

        listings = []
        for listings_item_data in self.listings:
            listings_item = listings_item_data.to_dict()
            listings.append(listings_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "listings": listings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_offer_listings_listings_item import SeoOfferListingsListingsItem  # noqa: PLC0415

        d = dict(src_dict)
        currency = SeoOfferListingsCurrency(d.pop("currency"))

        listings = []
        _listings = d.pop("listings")
        for listings_item_data in _listings:
            listings_item = SeoOfferListingsListingsItem.from_dict(listings_item_data)

            listings.append(listings_item)

        seo_offer_listings = cls(
            currency=currency,
            listings=listings,
        )

        seo_offer_listings.additional_properties = d
        return seo_offer_listings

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
