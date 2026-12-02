from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.admin_mrr_trend_days import AdminMrrTrendDays

if TYPE_CHECKING:
    from ..models.admin_mrr_trend_series_item import AdminMrrTrendSeriesItem


T = TypeVar("T", bound="AdminMrrTrend")


@_attrs_define
class AdminMrrTrend:
    """The admin MRR per family over a window of UTC days (`getAdminMrrTrend`).

    Attributes:
        days (AdminMrrTrendDays):
        since (datetime.date): First UTC day of the window.
        until (datetime.date): Last UTC day of the window (today).
        first_day (datetime.date | None): The first day ever recorded, or null when nothing has been recorded yet.
        series (list[AdminMrrTrendSeriesItem]):
    """

    days: AdminMrrTrendDays
    since: datetime.date
    until: datetime.date
    first_day: datetime.date | None
    series: list[AdminMrrTrendSeriesItem]

    def to_dict(self) -> dict[str, Any]:
        days = self.days.value

        since = self.since.isoformat()

        until = self.until.isoformat()

        first_day: None | str
        if isinstance(self.first_day, datetime.date):
            first_day = self.first_day.isoformat()
        else:
            first_day = self.first_day

        series = []
        for series_item_data in self.series:
            series_item = series_item_data.to_dict()
            series.append(series_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "days": days,
                "since": since,
                "until": until,
                "first_day": first_day,
                "series": series,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_mrr_trend_series_item import AdminMrrTrendSeriesItem  # noqa: PLC0415

        d = dict(src_dict)
        days = AdminMrrTrendDays(d.pop("days"))

        since = datetime.date.fromisoformat(d.pop("since"))

        until = datetime.date.fromisoformat(d.pop("until"))

        def _parse_first_day(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_day_type_0 = datetime.date.fromisoformat(data)

                return first_day_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        first_day = _parse_first_day(d.pop("first_day"))

        series = []
        _series = d.pop("series")
        for series_item_data in _series:
            series_item = AdminMrrTrendSeriesItem.from_dict(series_item_data)

            series.append(series_item)

        admin_mrr_trend = cls(
            days=days,
            since=since,
            until=until,
            first_day=first_day,
            series=series,
        )

        return admin_mrr_trend
