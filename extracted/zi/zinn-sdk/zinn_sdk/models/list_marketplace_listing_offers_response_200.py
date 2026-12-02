from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_deal_desk_notice import MarketplaceDealDeskNotice
    from ..models.marketplace_deal_offer import MarketplaceDealOffer


T = TypeVar("T", bound="ListMarketplaceListingOffersResponse200")


@_attrs_define
class ListMarketplaceListingOffersResponse200:
    """
    Attributes:
        available (bool):
        nda_signed (bool):
        currency (str):
        asking_minor (int):
        default_valid_days (int):
        max_valid_days (int):
        offers (list[MarketplaceDealOffer]):
        deal_desk (MarketplaceDealDeskNotice): s1014 L69 (docs/1068 §9d, owner Q17) — which of these negotiations our
            deal desk is helping with, free. Only THAT it is assisted; stage, notes and assignee are staff-only. Empty while
            the deal-desk switch is off for these organisations.
    """

    available: bool
    nda_signed: bool
    currency: str
    asking_minor: int
    default_valid_days: int
    max_valid_days: int
    offers: list[MarketplaceDealOffer]
    deal_desk: MarketplaceDealDeskNotice
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        nda_signed = self.nda_signed

        currency = self.currency

        asking_minor = self.asking_minor

        default_valid_days = self.default_valid_days

        max_valid_days = self.max_valid_days

        offers = []
        for offers_item_data in self.offers:
            offers_item = offers_item_data.to_dict()
            offers.append(offers_item)

        deal_desk = self.deal_desk.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "nda_signed": nda_signed,
                "currency": currency,
                "asking_minor": asking_minor,
                "default_valid_days": default_valid_days,
                "max_valid_days": max_valid_days,
                "offers": offers,
                "deal_desk": deal_desk,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_deal_desk_notice import MarketplaceDealDeskNotice  # noqa: PLC0415
        from ..models.marketplace_deal_offer import MarketplaceDealOffer  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        nda_signed = d.pop("nda_signed")

        currency = d.pop("currency")

        asking_minor = d.pop("asking_minor")

        default_valid_days = d.pop("default_valid_days")

        max_valid_days = d.pop("max_valid_days")

        offers = []
        _offers = d.pop("offers")
        for offers_item_data in _offers:
            offers_item = MarketplaceDealOffer.from_dict(offers_item_data)

            offers.append(offers_item)

        deal_desk = MarketplaceDealDeskNotice.from_dict(d.pop("deal_desk"))

        list_marketplace_listing_offers_response_200 = cls(
            available=available,
            nda_signed=nda_signed,
            currency=currency,
            asking_minor=asking_minor,
            default_valid_days=default_valid_days,
            max_valid_days=max_valid_days,
            offers=offers,
            deal_desk=deal_desk,
        )

        list_marketplace_listing_offers_response_200.additional_properties = d
        return list_marketplace_listing_offers_response_200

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
