from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.pro_discount_offer import ProDiscountOffer
    from ..models.pro_discount_terms import ProDiscountTerms


T = TypeVar("T", bound="ProDiscountList")


@_attrs_define
class ProDiscountList:
    """
    Attributes:
        org_id (UUID):
        eligible (bool): Whether this account holds a paid hosting plan, active and in good standing.
        terms (ProDiscountTerms): The hosting-customer discount's terms, read from the plugin registry.
        offers (list[ProDiscountOffer]):
    """

    org_id: UUID
    eligible: bool
    terms: ProDiscountTerms
    offers: list[ProDiscountOffer]

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        eligible = self.eligible

        terms = self.terms.to_dict()

        offers = []
        for offers_item_data in self.offers:
            offers_item = offers_item_data.to_dict()
            offers.append(offers_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "org_id": org_id,
                "eligible": eligible,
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
        org_id = UUID(d.pop("org_id"))

        eligible = d.pop("eligible")

        terms = ProDiscountTerms.from_dict(d.pop("terms"))

        offers = []
        _offers = d.pop("offers")
        for offers_item_data in _offers:
            offers_item = ProDiscountOffer.from_dict(offers_item_data)

            offers.append(offers_item)

        pro_discount_list = cls(
            org_id=org_id,
            eligible=eligible,
            terms=terms,
            offers=offers,
        )

        return pro_discount_list
