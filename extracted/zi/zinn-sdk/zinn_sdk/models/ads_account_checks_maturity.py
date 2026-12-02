from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAccountChecksMaturity")


@_attrs_define
class AdsAccountChecksMaturity:
    """
    Attributes:
        rate (float):
        clicks_needed (int):
        account_clicks (int):
        account_conversions (float):
        prior_rate (float):
        prior_clicks (int):
        window_days (int):
    """

    rate: float
    clicks_needed: int
    account_clicks: int
    account_conversions: float
    prior_rate: float
    prior_clicks: int
    window_days: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rate = self.rate

        clicks_needed = self.clicks_needed

        account_clicks = self.account_clicks

        account_conversions = self.account_conversions

        prior_rate = self.prior_rate

        prior_clicks = self.prior_clicks

        window_days = self.window_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rate": rate,
                "clicks_needed": clicks_needed,
                "account_clicks": account_clicks,
                "account_conversions": account_conversions,
                "prior_rate": prior_rate,
                "prior_clicks": prior_clicks,
                "window_days": window_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rate = d.pop("rate")

        clicks_needed = d.pop("clicks_needed")

        account_clicks = d.pop("account_clicks")

        account_conversions = d.pop("account_conversions")

        prior_rate = d.pop("prior_rate")

        prior_clicks = d.pop("prior_clicks")

        window_days = d.pop("window_days")

        ads_account_checks_maturity = cls(
            rate=rate,
            clicks_needed=clicks_needed,
            account_clicks=account_clicks,
            account_conversions=account_conversions,
            prior_rate=prior_rate,
            prior_clicks=prior_clicks,
            window_days=window_days,
        )

        ads_account_checks_maturity.additional_properties = d
        return ads_account_checks_maturity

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
