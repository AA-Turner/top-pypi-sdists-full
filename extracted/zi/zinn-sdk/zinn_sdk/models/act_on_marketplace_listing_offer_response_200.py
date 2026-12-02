from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_deal_offer import MarketplaceDealOffer


T = TypeVar("T", bound="ActOnMarketplaceListingOfferResponse200")


@_attrs_define
class ActOnMarketplaceListingOfferResponse200:
    """
    Attributes:
        offer (MarketplaceDealOffer): s1014 L69 (docs/1068 §8, Q13) — one offer or counter-offer in a buyer org's
            negotiation. `amount_minor` is integer minor units of `currency` (the listing's own; never converted). `terms`
            is the maker's words (Class B). `state` reads `expired` as soon as `expires_at` passes, even before the expiry
            timer relabels the row. `can` lists what the reader may do now. Nothing here moves money.
    """

    offer: MarketplaceDealOffer
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        offer = self.offer.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "offer": offer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_deal_offer import MarketplaceDealOffer  # noqa: PLC0415

        d = dict(src_dict)
        offer = MarketplaceDealOffer.from_dict(d.pop("offer"))

        act_on_marketplace_listing_offer_response_200 = cls(
            offer=offer,
        )

        act_on_marketplace_listing_offer_response_200.additional_properties = d
        return act_on_marketplace_listing_offer_response_200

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
