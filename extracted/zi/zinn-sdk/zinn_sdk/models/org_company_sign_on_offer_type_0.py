from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OrgCompanySignOnOfferType0")


@_attrs_define
class OrgCompanySignOnOfferType0:
    """
    Attributes:
        code (str):
        price_minor (int): Integer minor units of `currency`.
        currency (str):
        interval (str):
    """

    code: str
    price_minor: int
    currency: str
    interval: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        price_minor = self.price_minor

        currency = self.currency

        interval = self.interval

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "price_minor": price_minor,
                "currency": currency,
                "interval": interval,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        interval = d.pop("interval")

        org_company_sign_on_offer_type_0 = cls(
            code=code,
            price_minor=price_minor,
            currency=currency,
            interval=interval,
        )

        org_company_sign_on_offer_type_0.additional_properties = d
        return org_company_sign_on_offer_type_0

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
