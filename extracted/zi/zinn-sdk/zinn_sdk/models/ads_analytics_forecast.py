from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_analytics_forecast_state import AdsAnalyticsForecastState

if TYPE_CHECKING:
    from ..models.ads_analytics_forecast_ceiling import AdsAnalyticsForecastCeiling
    from ..models.ads_analytics_forecast_day import AdsAnalyticsForecastDay
    from ..models.ads_analytics_fx import AdsAnalyticsFx


T = TypeVar("T", bound="AdsAnalyticsForecast")


@_attrs_define
class AdsAnalyticsForecast:
    """
    Attributes:
        today (datetime.date):
        month_first_day (datetime.date):
        month_last_day (datetime.date):
        currency (str):
        fx (list[AdsAnalyticsFx]):
        unconverted (list[str]):
        accounts (int):
        spent_micros (int):
        forecast_micros (int):
        low_micros (int):
        high_micros (int):
        band_pct (int):
        rate_days (int):
        days_left (int):
        ceiling (AdsAnalyticsForecastCeiling):
        state (AdsAnalyticsForecastState):
        days (list[AdsAnalyticsForecastDay]):
    """

    today: datetime.date
    month_first_day: datetime.date
    month_last_day: datetime.date
    currency: str
    fx: list[AdsAnalyticsFx]
    unconverted: list[str]
    accounts: int
    spent_micros: int
    forecast_micros: int
    low_micros: int
    high_micros: int
    band_pct: int
    rate_days: int
    days_left: int
    ceiling: AdsAnalyticsForecastCeiling
    state: AdsAnalyticsForecastState
    days: list[AdsAnalyticsForecastDay]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        today = self.today.isoformat()

        month_first_day = self.month_first_day.isoformat()

        month_last_day = self.month_last_day.isoformat()

        currency = self.currency

        fx = []
        for fx_item_data in self.fx:
            fx_item = fx_item_data.to_dict()
            fx.append(fx_item)

        unconverted = self.unconverted

        accounts = self.accounts

        spent_micros = self.spent_micros

        forecast_micros = self.forecast_micros

        low_micros = self.low_micros

        high_micros = self.high_micros

        band_pct = self.band_pct

        rate_days = self.rate_days

        days_left = self.days_left

        ceiling = self.ceiling.to_dict()

        state = self.state.value

        days = []
        for days_item_data in self.days:
            days_item = days_item_data.to_dict()
            days.append(days_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "today": today,
                "month_first_day": month_first_day,
                "month_last_day": month_last_day,
                "currency": currency,
                "fx": fx,
                "unconverted": unconverted,
                "accounts": accounts,
                "spent_micros": spent_micros,
                "forecast_micros": forecast_micros,
                "low_micros": low_micros,
                "high_micros": high_micros,
                "band_pct": band_pct,
                "rate_days": rate_days,
                "days_left": days_left,
                "ceiling": ceiling,
                "state": state,
                "days": days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_forecast_ceiling import AdsAnalyticsForecastCeiling  # noqa: PLC0415
        from ..models.ads_analytics_forecast_day import AdsAnalyticsForecastDay  # noqa: PLC0415
        from ..models.ads_analytics_fx import AdsAnalyticsFx  # noqa: PLC0415

        d = dict(src_dict)
        today = datetime.date.fromisoformat(d.pop("today"))

        month_first_day = datetime.date.fromisoformat(d.pop("month_first_day"))

        month_last_day = datetime.date.fromisoformat(d.pop("month_last_day"))

        currency = d.pop("currency")

        fx = []
        _fx = d.pop("fx")
        for fx_item_data in _fx:
            fx_item = AdsAnalyticsFx.from_dict(fx_item_data)

            fx.append(fx_item)

        unconverted = cast(list[str], d.pop("unconverted"))

        accounts = d.pop("accounts")

        spent_micros = d.pop("spent_micros")

        forecast_micros = d.pop("forecast_micros")

        low_micros = d.pop("low_micros")

        high_micros = d.pop("high_micros")

        band_pct = d.pop("band_pct")

        rate_days = d.pop("rate_days")

        days_left = d.pop("days_left")

        ceiling = AdsAnalyticsForecastCeiling.from_dict(d.pop("ceiling"))

        state = AdsAnalyticsForecastState(d.pop("state"))

        days = []
        _days = d.pop("days")
        for days_item_data in _days:
            days_item = AdsAnalyticsForecastDay.from_dict(days_item_data)

            days.append(days_item)

        ads_analytics_forecast = cls(
            today=today,
            month_first_day=month_first_day,
            month_last_day=month_last_day,
            currency=currency,
            fx=fx,
            unconverted=unconverted,
            accounts=accounts,
            spent_micros=spent_micros,
            forecast_micros=forecast_micros,
            low_micros=low_micros,
            high_micros=high_micros,
            band_pct=band_pct,
            rate_days=rate_days,
            days_left=days_left,
            ceiling=ceiling,
            state=state,
            days=days,
        )

        ads_analytics_forecast.additional_properties = d
        return ads_analytics_forecast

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
