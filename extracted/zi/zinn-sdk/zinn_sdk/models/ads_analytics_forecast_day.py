from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAnalyticsForecastDay")


@_attrs_define
class AdsAnalyticsForecastDay:
    """
    Attributes:
        day (datetime.date):
        actual (int | None): Cumulative spend, before today.
        mid (int | None):
        low (int | None):
        high (int | None):
    """

    day: datetime.date
    actual: int | None
    mid: int | None
    low: int | None
    high: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        actual: int | None
        actual = self.actual

        mid: int | None
        mid = self.mid

        low: int | None
        low = self.low

        high: int | None
        high = self.high

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "actual": actual,
                "mid": mid,
                "low": low,
                "high": high,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        def _parse_actual(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        actual = _parse_actual(d.pop("actual"))

        def _parse_mid(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        mid = _parse_mid(d.pop("mid"))

        def _parse_low(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        low = _parse_low(d.pop("low"))

        def _parse_high(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        high = _parse_high(d.pop("high"))

        ads_analytics_forecast_day = cls(
            day=day,
            actual=actual,
            mid=mid,
            low=low,
            high=high,
        )

        ads_analytics_forecast_day.additional_properties = d
        return ads_analytics_forecast_day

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
