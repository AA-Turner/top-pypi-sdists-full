from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="EmailMarketingSmsPricesItem")


@_attrs_define
class EmailMarketingSmsPricesItem:
    """
    Attributes:
        country (str):
        price_usd_micros_per_part (int):
    """

    country: str
    price_usd_micros_per_part: int

    def to_dict(self) -> dict[str, Any]:
        country = self.country

        price_usd_micros_per_part = self.price_usd_micros_per_part

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "country": country,
                "price_usd_micros_per_part": price_usd_micros_per_part,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        country = d.pop("country")

        price_usd_micros_per_part = d.pop("price_usd_micros_per_part")

        email_marketing_sms_prices_item = cls(
            country=country,
            price_usd_micros_per_part=price_usd_micros_per_part,
        )

        return email_marketing_sms_prices_item
