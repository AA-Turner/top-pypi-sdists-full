from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_imported_history_state import AdsImportedHistoryState

T = TypeVar("T", bound="AdsImportedHistory")


@_attrs_define
class AdsImportedHistory:
    """za-263: the connected account's own history read back on Temporal (month by month, resumable, deferred to Google's
    reset when the day's op budget is spent). Money in integer micros; conversions in thousandths.

        Attributes:
            state (AdsImportedHistoryState):
            window_start (datetime.date | None):
            window_end (datetime.date | None):
            months_read (int):
            months_total (int):
            first_day (datetime.date | None):
            days_with_data (int):
            cost_micros (int):
            clicks (int):
            conversions_milli (int): RECORDED conversions x 1000 (MSALLCONV-FU2): every conversion the network recorded,
                biddable goal or not.
            value_micros (int):
            error (None | str):
    """

    state: AdsImportedHistoryState
    window_start: datetime.date | None
    window_end: datetime.date | None
    months_read: int
    months_total: int
    first_day: datetime.date | None
    days_with_data: int
    cost_micros: int
    clicks: int
    conversions_milli: int
    value_micros: int
    error: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        window_start: None | str
        if isinstance(self.window_start, datetime.date):
            window_start = self.window_start.isoformat()
        else:
            window_start = self.window_start

        window_end: None | str
        if isinstance(self.window_end, datetime.date):
            window_end = self.window_end.isoformat()
        else:
            window_end = self.window_end

        months_read = self.months_read

        months_total = self.months_total

        first_day: None | str
        if isinstance(self.first_day, datetime.date):
            first_day = self.first_day.isoformat()
        else:
            first_day = self.first_day

        days_with_data = self.days_with_data

        cost_micros = self.cost_micros

        clicks = self.clicks

        conversions_milli = self.conversions_milli

        value_micros = self.value_micros

        error: None | str
        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "window_start": window_start,
                "window_end": window_end,
                "months_read": months_read,
                "months_total": months_total,
                "first_day": first_day,
                "days_with_data": days_with_data,
                "cost_micros": cost_micros,
                "clicks": clicks,
                "conversions_milli": conversions_milli,
                "value_micros": value_micros,
                "error": error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = AdsImportedHistoryState(d.pop("state"))

        def _parse_window_start(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                window_start_type_0 = datetime.date.fromisoformat(data)

                return window_start_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        window_start = _parse_window_start(d.pop("window_start"))

        def _parse_window_end(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                window_end_type_0 = datetime.date.fromisoformat(data)

                return window_end_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        window_end = _parse_window_end(d.pop("window_end"))

        months_read = d.pop("months_read")

        months_total = d.pop("months_total")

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

        days_with_data = d.pop("days_with_data")

        cost_micros = d.pop("cost_micros")

        clicks = d.pop("clicks")

        conversions_milli = d.pop("conversions_milli")

        value_micros = d.pop("value_micros")

        def _parse_error(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        error = _parse_error(d.pop("error"))

        ads_imported_history = cls(
            state=state,
            window_start=window_start,
            window_end=window_end,
            months_read=months_read,
            months_total=months_total,
            first_day=first_day,
            days_with_data=days_with_data,
            cost_micros=cost_micros,
            clicks=clicks,
            conversions_milli=conversions_milli,
            value_micros=value_micros,
            error=error,
        )

        ads_imported_history.additional_properties = d
        return ads_imported_history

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
