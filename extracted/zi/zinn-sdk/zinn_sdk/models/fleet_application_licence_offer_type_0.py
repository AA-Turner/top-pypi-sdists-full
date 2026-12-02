from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="FleetApplicationLicenceOfferType0")


@_attrs_define
class FleetApplicationLicenceOfferType0:
    """The licence we sell with this application (create the site with `application_licence_source: zinn`), or `null` when
    it takes no licence or we are not selling one to the acting organisation just now (the sale has a launch switch;
    until it is on, only its pilot organisations are offered it). The price is per month, net of tax, in integer minor
    units.

        Attributes:
            tier (str):  Example: WHMCS Starter.
            price_monthly_minor (int):  Example: 1595.
            currency (str):  Example: USD.
    """

    tier: str
    price_monthly_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        tier = self.tier

        price_monthly_minor = self.price_monthly_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "tier": tier,
                "price_monthly_minor": price_monthly_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tier = d.pop("tier")

        price_monthly_minor = d.pop("price_monthly_minor")

        currency = d.pop("currency")

        fleet_application_licence_offer_type_0 = cls(
            tier=tier,
            price_monthly_minor=price_monthly_minor,
            currency=currency,
        )

        return fleet_application_licence_offer_type_0
