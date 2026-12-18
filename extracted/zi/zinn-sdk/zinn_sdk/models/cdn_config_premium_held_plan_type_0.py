from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cdn_config_premium_held_plan_type_0_interval import CdnConfigPremiumHeldPlanType0Interval

T = TypeVar("T", bound="CdnConfigPremiumHeldPlanType0")


@_attrs_define
class CdnConfigPremiumHeldPlanType0:
    """The Premium CDN plan this site holds, read off the same purchase as `premium_held_code`: what that purchase bills
    (`price_minor` in its own `currency`, integer minor units) and on which term (`interval`). Null when no plan is
    held. The tier confirm names this plan and price; `price_minor` at the top level is the legacy single Premium add-on
    and is never what a held plan costs.

        Attributes:
            code (str):
            allowance_gb (int):
            price_minor (int): The held purchase's price per term, integer minor units.
            currency (str): ISO-4217 code of price_minor (the purchase's currency).
            interval (CdnConfigPremiumHeldPlanType0Interval): The held purchase's billing term.
    """

    code: str
    allowance_gb: int
    price_minor: int
    currency: str
    interval: CdnConfigPremiumHeldPlanType0Interval
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        allowance_gb = self.allowance_gb

        price_minor = self.price_minor

        currency = self.currency

        interval = self.interval.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "allowance_gb": allowance_gb,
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

        allowance_gb = d.pop("allowance_gb")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        interval = CdnConfigPremiumHeldPlanType0Interval(d.pop("interval"))

        cdn_config_premium_held_plan_type_0 = cls(
            code=code,
            allowance_gb=allowance_gb,
            price_minor=price_minor,
            currency=currency,
            interval=interval,
        )

        cdn_config_premium_held_plan_type_0.additional_properties = d
        return cdn_config_premium_held_plan_type_0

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
