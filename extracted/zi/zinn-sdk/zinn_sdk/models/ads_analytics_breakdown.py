from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_analytics_breakdown_by import AdsAnalyticsBreakdownBy
from ..models.ads_analytics_frame_compare import AdsAnalyticsFrameCompare
from ..models.ads_analytics_frame_grain import AdsAnalyticsFrameGrain
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_analytics_fx import AdsAnalyticsFx
    from ..models.ads_analytics_row import AdsAnalyticsRow


T = TypeVar("T", bound="AdsAnalyticsBreakdown")


@_attrs_define
class AdsAnalyticsBreakdown:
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
        by (AdsAnalyticsBreakdownBy):
        total (int):
        offset (int):
        limit (int):
        rows (list[AdsAnalyticsRow]):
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
    by: AdsAnalyticsBreakdownBy
    total: int
    offset: int
    limit: int
    rows: list[AdsAnalyticsRow]
    unreported_networks: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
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

        by = self.by.value

        total = self.total

        offset = self.offset

        limit = self.limit

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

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
                "by": by,
                "total": total,
                "offset": offset,
                "limit": limit,
                "rows": rows,
            }
        )
        if unreported_networks is not UNSET:
            field_dict["unreported_networks"] = unreported_networks

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_fx import AdsAnalyticsFx  # noqa: PLC0415
        from ..models.ads_analytics_row import AdsAnalyticsRow  # noqa: PLC0415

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

        by = AdsAnalyticsBreakdownBy(d.pop("by"))

        total = d.pop("total")

        offset = d.pop("offset")

        limit = d.pop("limit")

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = AdsAnalyticsRow.from_dict(rows_item_data)

            rows.append(rows_item)

        unreported_networks = cast(list[str], d.pop("unreported_networks", UNSET))

        ads_analytics_breakdown = cls(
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
            by=by,
            total=total,
            offset=offset,
            limit=limit,
            rows=rows,
            unreported_networks=unreported_networks,
        )

        ads_analytics_breakdown.additional_properties = d
        return ads_analytics_breakdown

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
