from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_seasonal_planner_countries_item_source import AdsSeasonalPlannerCountriesItemSource

T = TypeVar("T", bound="AdsSeasonalPlannerCountriesItem")


@_attrs_define
class AdsSeasonalPlannerCountriesItem:
    """
    Attributes:
        country (str): ISO 3166-1 alpha-2
        source (AdsSeasonalPlannerCountriesItemSource):
        months (list[int | None]): Twelve demand indexes, January first (100 = the average month).
        conv_rate (list[int | None]): Twelve conversion-rate indexes, January first (history only).
        clicks (int):
        months_seen (int):
        conversions (int):
        measured_on (datetime.date):
    """

    country: str
    source: AdsSeasonalPlannerCountriesItemSource
    months: list[int | None]
    conv_rate: list[int | None]
    clicks: int
    months_seen: int
    conversions: int
    measured_on: datetime.date
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        country = self.country

        source = self.source.value

        months = []
        for months_item_data in self.months:
            months_item: int | None
            months_item = months_item_data
            months.append(months_item)

        conv_rate = []
        for conv_rate_item_data in self.conv_rate:
            conv_rate_item: int | None
            conv_rate_item = conv_rate_item_data
            conv_rate.append(conv_rate_item)

        clicks = self.clicks

        months_seen = self.months_seen

        conversions = self.conversions

        measured_on = self.measured_on.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "country": country,
                "source": source,
                "months": months,
                "conv_rate": conv_rate,
                "clicks": clicks,
                "months_seen": months_seen,
                "conversions": conversions,
                "measured_on": measured_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        country = d.pop("country")

        source = AdsSeasonalPlannerCountriesItemSource(d.pop("source"))

        months = []
        _months = d.pop("months")
        for months_item_data in _months:

            def _parse_months_item(data: object) -> int | None:
                if data is None:
                    return data
                return cast(int | None, data)

            months_item = _parse_months_item(months_item_data)

            months.append(months_item)

        conv_rate = []
        _conv_rate = d.pop("conv_rate")
        for conv_rate_item_data in _conv_rate:

            def _parse_conv_rate_item(data: object) -> int | None:
                if data is None:
                    return data
                return cast(int | None, data)

            conv_rate_item = _parse_conv_rate_item(conv_rate_item_data)

            conv_rate.append(conv_rate_item)

        clicks = d.pop("clicks")

        months_seen = d.pop("months_seen")

        conversions = d.pop("conversions")

        measured_on = datetime.date.fromisoformat(d.pop("measured_on"))

        ads_seasonal_planner_countries_item = cls(
            country=country,
            source=source,
            months=months,
            conv_rate=conv_rate,
            clicks=clicks,
            months_seen=months_seen,
            conversions=conversions,
            measured_on=measured_on,
        )

        ads_seasonal_planner_countries_item.additional_properties = d
        return ads_seasonal_planner_countries_item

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
