from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_analytics_frame_compare import AdsAnalyticsFrameCompare
from ..models.ads_analytics_frame_grain import AdsAnalyticsFrameGrain
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_analytics_figures import AdsAnalyticsFigures
    from ..models.ads_analytics_fx import AdsAnalyticsFx
    from ..models.ads_analytics_series import AdsAnalyticsSeries
    from ..models.ads_analytics_summary_by_currency_item import AdsAnalyticsSummaryByCurrencyItem


T = TypeVar("T", bound="AdsAnalyticsSummary")


@_attrs_define
class AdsAnalyticsSummary:
    """
    Attributes:
        first_day (datetime.date):
        last_day (datetime.date):
        range_ (str):
        compare (AdsAnalyticsFrameCompare):
        compare_first_day (datetime.date | None):
        compare_last_day (datetime.date | None):
        grain (AdsAnalyticsFrameGrain):
        currency (str):
        fx (list[AdsAnalyticsFx]):
        unconverted (list[str]): Currencies left out of the blended figures for want of a stored rate; `???` stands for
            accounts whose currency is not known.
        accounts (int):
        current (AdsAnalyticsFigures):
        previous (AdsAnalyticsFigures | None):
        sparklines (AdsAnalyticsSeries):
        previous_sparklines (AdsAnalyticsSeries | None):
        by_currency (list[AdsAnalyticsSummaryByCurrencyItem]):
        unreported_networks (list[str] | Unset): za-283: networks in scope whose figures are NOT in this read because
            the network does not report the level it reads (a country board or filter reads country figures; X reports no
            country). Shown as a note, never as zero. Absent on a read cached before za-283's device car.
    """

    first_day: datetime.date
    last_day: datetime.date
    range_: str
    compare: AdsAnalyticsFrameCompare
    compare_first_day: datetime.date | None
    compare_last_day: datetime.date | None
    grain: AdsAnalyticsFrameGrain
    currency: str
    fx: list[AdsAnalyticsFx]
    unconverted: list[str]
    accounts: int
    current: AdsAnalyticsFigures
    previous: AdsAnalyticsFigures | None
    sparklines: AdsAnalyticsSeries
    previous_sparklines: AdsAnalyticsSeries | None
    by_currency: list[AdsAnalyticsSummaryByCurrencyItem]
    unreported_networks: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_analytics_figures import AdsAnalyticsFigures  # noqa: PLC0415
        from ..models.ads_analytics_series import AdsAnalyticsSeries  # noqa: PLC0415

        first_day = self.first_day.isoformat()

        last_day = self.last_day.isoformat()

        range_ = self.range_

        compare = self.compare.value

        compare_first_day: None | str
        if isinstance(self.compare_first_day, datetime.date):
            compare_first_day = self.compare_first_day.isoformat()
        else:
            compare_first_day = self.compare_first_day

        compare_last_day: None | str
        if isinstance(self.compare_last_day, datetime.date):
            compare_last_day = self.compare_last_day.isoformat()
        else:
            compare_last_day = self.compare_last_day

        grain = self.grain.value

        currency = self.currency

        fx = []
        for fx_item_data in self.fx:
            fx_item = fx_item_data.to_dict()
            fx.append(fx_item)

        unconverted = self.unconverted

        accounts = self.accounts

        current = self.current.to_dict()

        previous: dict[str, Any] | None
        if isinstance(self.previous, AdsAnalyticsFigures):
            previous = self.previous.to_dict()
        else:
            previous = self.previous

        sparklines = self.sparklines.to_dict()

        previous_sparklines: dict[str, Any] | None
        if isinstance(self.previous_sparklines, AdsAnalyticsSeries):
            previous_sparklines = self.previous_sparklines.to_dict()
        else:
            previous_sparklines = self.previous_sparklines

        by_currency = []
        for by_currency_item_data in self.by_currency:
            by_currency_item = by_currency_item_data.to_dict()
            by_currency.append(by_currency_item)

        unreported_networks: list[str] | Unset = UNSET
        if not isinstance(self.unreported_networks, Unset):
            unreported_networks = self.unreported_networks

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "first_day": first_day,
                "last_day": last_day,
                "range": range_,
                "compare": compare,
                "compare_first_day": compare_first_day,
                "compare_last_day": compare_last_day,
                "grain": grain,
                "currency": currency,
                "fx": fx,
                "unconverted": unconverted,
                "accounts": accounts,
                "current": current,
                "previous": previous,
                "sparklines": sparklines,
                "previous_sparklines": previous_sparklines,
                "by_currency": by_currency,
            }
        )
        if unreported_networks is not UNSET:
            field_dict["unreported_networks"] = unreported_networks

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_figures import AdsAnalyticsFigures  # noqa: PLC0415
        from ..models.ads_analytics_fx import AdsAnalyticsFx  # noqa: PLC0415
        from ..models.ads_analytics_series import AdsAnalyticsSeries  # noqa: PLC0415
        from ..models.ads_analytics_summary_by_currency_item import AdsAnalyticsSummaryByCurrencyItem  # noqa: PLC0415

        d = dict(src_dict)
        first_day = datetime.date.fromisoformat(d.pop("first_day"))

        last_day = datetime.date.fromisoformat(d.pop("last_day"))

        range_ = d.pop("range")

        compare = AdsAnalyticsFrameCompare(d.pop("compare"))

        def _parse_compare_first_day(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                compare_first_day_type_0 = datetime.date.fromisoformat(data)

                return compare_first_day_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        compare_first_day = _parse_compare_first_day(d.pop("compare_first_day"))

        def _parse_compare_last_day(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                compare_last_day_type_0 = datetime.date.fromisoformat(data)

                return compare_last_day_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        compare_last_day = _parse_compare_last_day(d.pop("compare_last_day"))

        grain = AdsAnalyticsFrameGrain(d.pop("grain"))

        currency = d.pop("currency")

        fx = []
        _fx = d.pop("fx")
        for fx_item_data in _fx:
            fx_item = AdsAnalyticsFx.from_dict(fx_item_data)

            fx.append(fx_item)

        unconverted = cast(list[str], d.pop("unconverted"))

        accounts = d.pop("accounts")

        current = AdsAnalyticsFigures.from_dict(d.pop("current"))

        def _parse_previous(data: object) -> AdsAnalyticsFigures | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                previous_type_1 = AdsAnalyticsFigures.from_dict(data)

                return previous_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAnalyticsFigures | None, data)

        previous = _parse_previous(d.pop("previous"))

        sparklines = AdsAnalyticsSeries.from_dict(d.pop("sparklines"))

        def _parse_previous_sparklines(data: object) -> AdsAnalyticsSeries | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                previous_sparklines_type_1 = AdsAnalyticsSeries.from_dict(data)

                return previous_sparklines_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAnalyticsSeries | None, data)

        previous_sparklines = _parse_previous_sparklines(d.pop("previous_sparklines"))

        by_currency = []
        _by_currency = d.pop("by_currency")
        for by_currency_item_data in _by_currency:
            by_currency_item = AdsAnalyticsSummaryByCurrencyItem.from_dict(by_currency_item_data)

            by_currency.append(by_currency_item)

        unreported_networks = cast(list[str], d.pop("unreported_networks", UNSET))

        ads_analytics_summary = cls(
            first_day=first_day,
            last_day=last_day,
            range_=range_,
            compare=compare,
            compare_first_day=compare_first_day,
            compare_last_day=compare_last_day,
            grain=grain,
            currency=currency,
            fx=fx,
            unconverted=unconverted,
            accounts=accounts,
            current=current,
            previous=previous,
            sparklines=sparklines,
            previous_sparklines=previous_sparklines,
            by_currency=by_currency,
            unreported_networks=unreported_networks,
        )

        ads_analytics_summary.additional_properties = d
        return ads_analytics_summary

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
