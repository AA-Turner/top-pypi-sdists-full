from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteCdnUsageTier")


@_attrs_define
class SiteCdnUsageTier:
    """
    Attributes:
        code (str):  Example: small.
        enough (bool): Whether this top-up lifts the site back under its allowance this month (spend < allowance +
            extra). A top-up that is not `enough` would leave the CDN paused, so it is refused (V1 parity, docs/1302 §1).
        name (str):
        extra_micros (int): Extra allowance this top-up adds for the rest of the month, in micro-USD.
        price_minor (int): Price in integer minor units of `currency`.
        currency (str):  Example: USD.
    """

    code: str
    enough: bool
    name: str
    extra_micros: int
    price_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        enough = self.enough

        name = self.name

        extra_micros = self.extra_micros

        price_minor = self.price_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "enough": enough,
                "name": name,
                "extra_micros": extra_micros,
                "price_minor": price_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        enough = d.pop("enough")

        name = d.pop("name")

        extra_micros = d.pop("extra_micros")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        site_cdn_usage_tier = cls(
            code=code,
            enough=enough,
            name=name,
            extra_micros=extra_micros,
            price_minor=price_minor,
            currency=currency,
        )

        site_cdn_usage_tier.additional_properties = d
        return site_cdn_usage_tier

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
