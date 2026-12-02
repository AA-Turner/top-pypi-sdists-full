from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_offer_domain_results_results_item_price_type_0 import SeoOfferDomainResultsResultsItemPriceType0


T = TypeVar("T", bound="SeoOfferDomainResultsResultsItem")


@_attrs_define
class SeoOfferDomainResultsResultsItem:
    """
    Attributes:
        fqdn (str):
        available (bool):
        premium (bool):
        reason (str):
        price (None | SeoOfferDomainResultsResultsItemPriceType0 | Unset):
    """

    fqdn: str
    available: bool
    premium: bool
    reason: str
    price: None | SeoOfferDomainResultsResultsItemPriceType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_offer_domain_results_results_item_price_type_0 import (
            SeoOfferDomainResultsResultsItemPriceType0,  # noqa: PLC0415
        )

        fqdn = self.fqdn

        available = self.available

        premium = self.premium

        reason = self.reason

        price: dict[str, Any] | None | Unset
        if isinstance(self.price, Unset):
            price = UNSET
        elif isinstance(self.price, SeoOfferDomainResultsResultsItemPriceType0):
            price = self.price.to_dict()
        else:
            price = self.price

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "available": available,
                "premium": premium,
                "reason": reason,
            }
        )
        if price is not UNSET:
            field_dict["price"] = price

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_offer_domain_results_results_item_price_type_0 import (
            SeoOfferDomainResultsResultsItemPriceType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        available = d.pop("available")

        premium = d.pop("premium")

        reason = d.pop("reason")

        def _parse_price(data: object) -> None | SeoOfferDomainResultsResultsItemPriceType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_type_0 = SeoOfferDomainResultsResultsItemPriceType0.from_dict(data)

                return price_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoOfferDomainResultsResultsItemPriceType0 | Unset, data)

        price = _parse_price(d.pop("price", UNSET))

        seo_offer_domain_results_results_item = cls(
            fqdn=fqdn,
            available=available,
            premium=premium,
            reason=reason,
            price=price,
        )

        seo_offer_domain_results_results_item.additional_properties = d
        return seo_offer_domain_results_results_item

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
