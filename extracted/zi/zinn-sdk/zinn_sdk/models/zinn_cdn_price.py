from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.zinn_cdn_price_currency import ZinnCdnPriceCurrency

if TYPE_CHECKING:
    from ..models.zinn_cdn_price_per_gb_micros import ZinnCdnPricePerGbMicros


T = TypeVar("T", bound="ZinnCdnPrice")


@_attrs_define
class ZinnCdnPrice:
    """
    Attributes:
        vendor (str):
        currency (ZinnCdnPriceCurrency):
        monthly_minimum_micros (int): The monthly minimum per site, USD micros (pro-rated).
        per_gb_micros (ZinnCdnPricePerGbMicros): USD micros per decimal GB, per billing band (eu_na, asia_oceania,
            south_america, middle_east_africa).
    """

    vendor: str
    currency: ZinnCdnPriceCurrency
    monthly_minimum_micros: int
    per_gb_micros: ZinnCdnPricePerGbMicros
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendor = self.vendor

        currency = self.currency.value

        monthly_minimum_micros = self.monthly_minimum_micros

        per_gb_micros = self.per_gb_micros.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor": vendor,
                "currency": currency,
                "monthly_minimum_micros": monthly_minimum_micros,
                "per_gb_micros": per_gb_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zinn_cdn_price_per_gb_micros import ZinnCdnPricePerGbMicros  # noqa: PLC0415

        d = dict(src_dict)
        vendor = d.pop("vendor")

        currency = ZinnCdnPriceCurrency(d.pop("currency"))

        monthly_minimum_micros = d.pop("monthly_minimum_micros")

        per_gb_micros = ZinnCdnPricePerGbMicros.from_dict(d.pop("per_gb_micros"))

        zinn_cdn_price = cls(
            vendor=vendor,
            currency=currency,
            monthly_minimum_micros=monthly_minimum_micros,
            per_gb_micros=per_gb_micros,
        )

        zinn_cdn_price.additional_properties = d
        return zinn_cdn_price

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
