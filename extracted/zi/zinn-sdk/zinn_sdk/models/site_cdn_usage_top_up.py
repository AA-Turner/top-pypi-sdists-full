from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_cdn_usage import SiteCdnUsage


T = TypeVar("T", bound="SiteCdnUsageTopUp")


@_attrs_define
class SiteCdnUsageTopUp:
    """
    Attributes:
        tier (str):
        extra_micros (int):
        price_minor (int):
        currency (str):
        period (str):
        usage (SiteCdnUsage):
    """

    tier: str
    extra_micros: int
    price_minor: int
    currency: str
    period: str
    usage: SiteCdnUsage
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tier = self.tier

        extra_micros = self.extra_micros

        price_minor = self.price_minor

        currency = self.currency

        period = self.period

        usage = self.usage.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tier": tier,
                "extra_micros": extra_micros,
                "price_minor": price_minor,
                "currency": currency,
                "period": period,
                "usage": usage,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cdn_usage import SiteCdnUsage  # noqa: PLC0415

        d = dict(src_dict)
        tier = d.pop("tier")

        extra_micros = d.pop("extra_micros")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        period = d.pop("period")

        usage = SiteCdnUsage.from_dict(d.pop("usage"))

        site_cdn_usage_top_up = cls(
            tier=tier,
            extra_micros=extra_micros,
            price_minor=price_minor,
            currency=currency,
            period=period,
            usage=usage,
        )

        site_cdn_usage_top_up.additional_properties = d
        return site_cdn_usage_top_up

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
