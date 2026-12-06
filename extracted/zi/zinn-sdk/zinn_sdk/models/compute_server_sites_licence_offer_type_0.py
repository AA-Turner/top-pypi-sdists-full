from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeServerSitesLicenceOfferType0")


@_attrs_define
class ComputeServerSitesLicenceOfferType0:
    """CP-APPS r3 (owner order A326). The WHMCS licence we sell with a deploy (the default `application_licence_source:
    zinn`): its tier and monthly price, billed from the first successful install. `null` while none is on sale to this
    organisation; the dialog then offers the customer's own key only.

        Attributes:
            tier (str):
            price_monthly_minor (int):
            currency (str):
    """

    tier: str
    price_monthly_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tier = self.tier

        price_monthly_minor = self.price_monthly_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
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

        compute_server_sites_licence_offer_type_0 = cls(
            tier=tier,
            price_monthly_minor=price_monthly_minor,
            currency=currency,
        )

        compute_server_sites_licence_offer_type_0.additional_properties = d
        return compute_server_sites_licence_offer_type_0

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
