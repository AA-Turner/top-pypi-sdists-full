from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.analytics_day_point import AnalyticsDayPoint
    from ..models.analytics_dimension import AnalyticsDimension


T = TypeVar("T", bound="AnalyticsTraffic")


@_attrs_define
class AnalyticsTraffic:
    """Traffic for one window. ⛔ When `available` is `false` the counts are `null`, not `0` — a blind instrument must not
    be readable as a quiet week.

        Attributes:
            available (bool): False when the behavioural backend could not answer.
            reason (str): Why it could not answer. Empty when `available` is true.
            since (datetime.date):
            until (datetime.date):
            page_views (int | None):
            visitors (int | None):
            by_day (list[AnalyticsDayPoint] | Unset):
            top_paths (list[AnalyticsDimension] | Unset):
            by_locale (list[AnalyticsDimension] | Unset):
            by_referrer (list[AnalyticsDimension] | Unset):
            outbound (list[AnalyticsDimension] | Unset):
    """

    available: bool
    reason: str
    since: datetime.date
    until: datetime.date
    page_views: int | None
    visitors: int | None
    by_day: list[AnalyticsDayPoint] | Unset = UNSET
    top_paths: list[AnalyticsDimension] | Unset = UNSET
    by_locale: list[AnalyticsDimension] | Unset = UNSET
    by_referrer: list[AnalyticsDimension] | Unset = UNSET
    outbound: list[AnalyticsDimension] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        reason = self.reason

        since = self.since.isoformat()

        until = self.until.isoformat()

        page_views: int | None
        page_views = self.page_views

        visitors: int | None
        visitors = self.visitors

        by_day: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.by_day, Unset):
            by_day = []
            for by_day_item_data in self.by_day:
                by_day_item = by_day_item_data.to_dict()
                by_day.append(by_day_item)

        top_paths: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.top_paths, Unset):
            top_paths = []
            for top_paths_item_data in self.top_paths:
                top_paths_item = top_paths_item_data.to_dict()
                top_paths.append(top_paths_item)

        by_locale: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.by_locale, Unset):
            by_locale = []
            for by_locale_item_data in self.by_locale:
                by_locale_item = by_locale_item_data.to_dict()
                by_locale.append(by_locale_item)

        by_referrer: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.by_referrer, Unset):
            by_referrer = []
            for by_referrer_item_data in self.by_referrer:
                by_referrer_item = by_referrer_item_data.to_dict()
                by_referrer.append(by_referrer_item)

        outbound: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.outbound, Unset):
            outbound = []
            for outbound_item_data in self.outbound:
                outbound_item = outbound_item_data.to_dict()
                outbound.append(outbound_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "reason": reason,
                "since": since,
                "until": until,
                "page_views": page_views,
                "visitors": visitors,
            }
        )
        if by_day is not UNSET:
            field_dict["by_day"] = by_day
        if top_paths is not UNSET:
            field_dict["top_paths"] = top_paths
        if by_locale is not UNSET:
            field_dict["by_locale"] = by_locale
        if by_referrer is not UNSET:
            field_dict["by_referrer"] = by_referrer
        if outbound is not UNSET:
            field_dict["outbound"] = outbound

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.analytics_day_point import AnalyticsDayPoint  # noqa: PLC0415
        from ..models.analytics_dimension import AnalyticsDimension  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        reason = d.pop("reason")

        since = datetime.date.fromisoformat(d.pop("since"))

        until = datetime.date.fromisoformat(d.pop("until"))

        def _parse_page_views(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        page_views = _parse_page_views(d.pop("page_views"))

        def _parse_visitors(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        visitors = _parse_visitors(d.pop("visitors"))

        _by_day = d.pop("by_day", UNSET)
        by_day: list[AnalyticsDayPoint] | Unset = UNSET
        if _by_day is not UNSET:
            by_day = []
            for by_day_item_data in _by_day:
                by_day_item = AnalyticsDayPoint.from_dict(by_day_item_data)

                by_day.append(by_day_item)

        _top_paths = d.pop("top_paths", UNSET)
        top_paths: list[AnalyticsDimension] | Unset = UNSET
        if _top_paths is not UNSET:
            top_paths = []
            for top_paths_item_data in _top_paths:
                top_paths_item = AnalyticsDimension.from_dict(top_paths_item_data)

                top_paths.append(top_paths_item)

        _by_locale = d.pop("by_locale", UNSET)
        by_locale: list[AnalyticsDimension] | Unset = UNSET
        if _by_locale is not UNSET:
            by_locale = []
            for by_locale_item_data in _by_locale:
                by_locale_item = AnalyticsDimension.from_dict(by_locale_item_data)

                by_locale.append(by_locale_item)

        _by_referrer = d.pop("by_referrer", UNSET)
        by_referrer: list[AnalyticsDimension] | Unset = UNSET
        if _by_referrer is not UNSET:
            by_referrer = []
            for by_referrer_item_data in _by_referrer:
                by_referrer_item = AnalyticsDimension.from_dict(by_referrer_item_data)

                by_referrer.append(by_referrer_item)

        _outbound = d.pop("outbound", UNSET)
        outbound: list[AnalyticsDimension] | Unset = UNSET
        if _outbound is not UNSET:
            outbound = []
            for outbound_item_data in _outbound:
                outbound_item = AnalyticsDimension.from_dict(outbound_item_data)

                outbound.append(outbound_item)

        analytics_traffic = cls(
            available=available,
            reason=reason,
            since=since,
            until=until,
            page_views=page_views,
            visitors=visitors,
            by_day=by_day,
            top_paths=top_paths,
            by_locale=by_locale,
            by_referrer=by_referrer,
            outbound=outbound,
        )

        analytics_traffic.additional_properties = d
        return analytics_traffic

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
