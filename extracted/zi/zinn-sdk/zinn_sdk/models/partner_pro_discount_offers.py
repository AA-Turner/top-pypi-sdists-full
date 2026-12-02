from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.pro_discount_offer import ProDiscountOffer
    from ..models.pro_discount_terms import ProDiscountTerms


T = TypeVar("T", bound="PartnerProDiscountOffers")


@_attrs_define
class PartnerProDiscountOffers:
    """
    Attributes:
        terms (ProDiscountTerms): The hosting-customer discount's terms, read from the plugin registry.
        offers (list[ProDiscountOffer]):
    """

    terms: ProDiscountTerms
    offers: list[ProDiscountOffer]

    def to_dict(self) -> dict[str, Any]:
        terms = self.terms.to_dict()

        offers = []
        for offers_item_data in self.offers:
            offers_item = offers_item_data.to_dict()
            offers.append(offers_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "terms": terms,
                "offers": offers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pro_discount_offer import ProDiscountOffer  # noqa: PLC0415
        from ..models.pro_discount_terms import ProDiscountTerms  # noqa: PLC0415

        d = dict(src_dict)
        terms = ProDiscountTerms.from_dict(d.pop("terms"))

        offers = []
        _offers = d.pop("offers")
        for offers_item_data in _offers:
            offers_item = ProDiscountOffer.from_dict(offers_item_data)

            offers.append(offers_item)

        partner_pro_discount_offers = cls(
            terms=terms,
            offers=offers,
        )

        return partner_pro_discount_offers
