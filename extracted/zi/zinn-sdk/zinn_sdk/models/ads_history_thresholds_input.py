from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsHistoryThresholdsInput")


@_attrs_define
class AdsHistoryThresholdsInput:
    """Any of the thresholds (the rest keep their Recommended value), or `{reset: true}` for the defaults.

    Attributes:
        window_days (int | Unset):
        min_customers_total (int | Unset):
        min_clicks_country (int | Unset):
        min_customers_country (int | Unset):
        start_revenue_share_pct (int | Unset):
        max_start_countries (int | Unset):
        exclude_min_spend_pct_of_cpa (int | Unset):
        device_min_clicks (int | Unset):
        device_modifier_min_pct (int | Unset):
        device_modifier_max_pct (int | Unset):
        device_modifier_min_change_pct (int | Unset):
        revenue_sources (list[str] | Unset):
        reset (bool | Unset):
    """

    window_days: int | Unset = UNSET
    min_customers_total: int | Unset = UNSET
    min_clicks_country: int | Unset = UNSET
    min_customers_country: int | Unset = UNSET
    start_revenue_share_pct: int | Unset = UNSET
    max_start_countries: int | Unset = UNSET
    exclude_min_spend_pct_of_cpa: int | Unset = UNSET
    device_min_clicks: int | Unset = UNSET
    device_modifier_min_pct: int | Unset = UNSET
    device_modifier_max_pct: int | Unset = UNSET
    device_modifier_min_change_pct: int | Unset = UNSET
    revenue_sources: list[str] | Unset = UNSET
    reset: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        window_days = self.window_days

        min_customers_total = self.min_customers_total

        min_clicks_country = self.min_clicks_country

        min_customers_country = self.min_customers_country

        start_revenue_share_pct = self.start_revenue_share_pct

        max_start_countries = self.max_start_countries

        exclude_min_spend_pct_of_cpa = self.exclude_min_spend_pct_of_cpa

        device_min_clicks = self.device_min_clicks

        device_modifier_min_pct = self.device_modifier_min_pct

        device_modifier_max_pct = self.device_modifier_max_pct

        device_modifier_min_change_pct = self.device_modifier_min_change_pct

        revenue_sources: list[str] | Unset = UNSET
        if not isinstance(self.revenue_sources, Unset):
            revenue_sources = self.revenue_sources

        reset = self.reset

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if window_days is not UNSET:
            field_dict["window_days"] = window_days
        if min_customers_total is not UNSET:
            field_dict["min_customers_total"] = min_customers_total
        if min_clicks_country is not UNSET:
            field_dict["min_clicks_country"] = min_clicks_country
        if min_customers_country is not UNSET:
            field_dict["min_customers_country"] = min_customers_country
        if start_revenue_share_pct is not UNSET:
            field_dict["start_revenue_share_pct"] = start_revenue_share_pct
        if max_start_countries is not UNSET:
            field_dict["max_start_countries"] = max_start_countries
        if exclude_min_spend_pct_of_cpa is not UNSET:
            field_dict["exclude_min_spend_pct_of_cpa"] = exclude_min_spend_pct_of_cpa
        if device_min_clicks is not UNSET:
            field_dict["device_min_clicks"] = device_min_clicks
        if device_modifier_min_pct is not UNSET:
            field_dict["device_modifier_min_pct"] = device_modifier_min_pct
        if device_modifier_max_pct is not UNSET:
            field_dict["device_modifier_max_pct"] = device_modifier_max_pct
        if device_modifier_min_change_pct is not UNSET:
            field_dict["device_modifier_min_change_pct"] = device_modifier_min_change_pct
        if revenue_sources is not UNSET:
            field_dict["revenue_sources"] = revenue_sources
        if reset is not UNSET:
            field_dict["reset"] = reset

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        window_days = d.pop("window_days", UNSET)

        min_customers_total = d.pop("min_customers_total", UNSET)

        min_clicks_country = d.pop("min_clicks_country", UNSET)

        min_customers_country = d.pop("min_customers_country", UNSET)

        start_revenue_share_pct = d.pop("start_revenue_share_pct", UNSET)

        max_start_countries = d.pop("max_start_countries", UNSET)

        exclude_min_spend_pct_of_cpa = d.pop("exclude_min_spend_pct_of_cpa", UNSET)

        device_min_clicks = d.pop("device_min_clicks", UNSET)

        device_modifier_min_pct = d.pop("device_modifier_min_pct", UNSET)

        device_modifier_max_pct = d.pop("device_modifier_max_pct", UNSET)

        device_modifier_min_change_pct = d.pop("device_modifier_min_change_pct", UNSET)

        revenue_sources = cast(list[str], d.pop("revenue_sources", UNSET))

        reset = d.pop("reset", UNSET)

        ads_history_thresholds_input = cls(
            window_days=window_days,
            min_customers_total=min_customers_total,
            min_clicks_country=min_clicks_country,
            min_customers_country=min_customers_country,
            start_revenue_share_pct=start_revenue_share_pct,
            max_start_countries=max_start_countries,
            exclude_min_spend_pct_of_cpa=exclude_min_spend_pct_of_cpa,
            device_min_clicks=device_min_clicks,
            device_modifier_min_pct=device_modifier_min_pct,
            device_modifier_max_pct=device_modifier_max_pct,
            device_modifier_min_change_pct=device_modifier_min_change_pct,
            revenue_sources=revenue_sources,
            reset=reset,
        )

        ads_history_thresholds_input.additional_properties = d
        return ads_history_thresholds_input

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
