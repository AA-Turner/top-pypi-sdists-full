from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdsCountryCutRecommended")


@_attrs_define
class AdsCountryCutRecommended:
    """COUNTRYCUT — our recommended values, in the connection's currency.

    Attributes:
        window_days (int):
        spend_minor (int | None): £25 in the account currency at today's stored rate; null = no stored rate.
        spend_gbp_minor (int):
        currency (str):
        share_pct (int):
        rate_pct (int):
    """

    window_days: int
    spend_minor: int | None
    spend_gbp_minor: int
    currency: str
    share_pct: int
    rate_pct: int

    def to_dict(self) -> dict[str, Any]:
        window_days = self.window_days

        spend_minor: int | None
        spend_minor = self.spend_minor

        spend_gbp_minor = self.spend_gbp_minor

        currency = self.currency

        share_pct = self.share_pct

        rate_pct = self.rate_pct

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "window_days": window_days,
                "spend_minor": spend_minor,
                "spend_gbp_minor": spend_gbp_minor,
                "currency": currency,
                "share_pct": share_pct,
                "rate_pct": rate_pct,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        window_days = d.pop("window_days")

        def _parse_spend_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        spend_minor = _parse_spend_minor(d.pop("spend_minor"))

        spend_gbp_minor = d.pop("spend_gbp_minor")

        currency = d.pop("currency")

        share_pct = d.pop("share_pct")

        rate_pct = d.pop("rate_pct")

        ads_country_cut_recommended = cls(
            window_days=window_days,
            spend_minor=spend_minor,
            spend_gbp_minor=spend_gbp_minor,
            currency=currency,
            share_pct=share_pct,
            rate_pct=rate_pct,
        )

        return ads_country_cut_recommended
