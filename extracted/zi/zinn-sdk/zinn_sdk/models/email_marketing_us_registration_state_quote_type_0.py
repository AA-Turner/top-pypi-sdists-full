from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="EmailMarketingUsRegistrationStateQuoteType0")


@_attrs_define
class EmailMarketingUsRegistrationStateQuoteType0:
    """
    Attributes:
        upfront_price_usd_micros (int):
        nonrefundable_price_usd_micros (int): The part of the upfront price that cannot be refunded once submitted (the
            registration fee, the carriers' review fee and the campaign's first months, which the carriers bill up front
            even when they reject it). Shown before paying and acknowledged with `fees_acknowledged`.
        monthly_price_usd_micros (int):
        upfront_months (int):
    """

    upfront_price_usd_micros: int
    nonrefundable_price_usd_micros: int
    monthly_price_usd_micros: int
    upfront_months: int

    def to_dict(self) -> dict[str, Any]:
        upfront_price_usd_micros = self.upfront_price_usd_micros

        nonrefundable_price_usd_micros = self.nonrefundable_price_usd_micros

        monthly_price_usd_micros = self.monthly_price_usd_micros

        upfront_months = self.upfront_months

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "upfront_price_usd_micros": upfront_price_usd_micros,
                "nonrefundable_price_usd_micros": nonrefundable_price_usd_micros,
                "monthly_price_usd_micros": monthly_price_usd_micros,
                "upfront_months": upfront_months,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        upfront_price_usd_micros = d.pop("upfront_price_usd_micros")

        nonrefundable_price_usd_micros = d.pop("nonrefundable_price_usd_micros")

        monthly_price_usd_micros = d.pop("monthly_price_usd_micros")

        upfront_months = d.pop("upfront_months")

        email_marketing_us_registration_state_quote_type_0 = cls(
            upfront_price_usd_micros=upfront_price_usd_micros,
            nonrefundable_price_usd_micros=nonrefundable_price_usd_micros,
            monthly_price_usd_micros=monthly_price_usd_micros,
            upfront_months=upfront_months,
        )

        return email_marketing_us_registration_state_quote_type_0
