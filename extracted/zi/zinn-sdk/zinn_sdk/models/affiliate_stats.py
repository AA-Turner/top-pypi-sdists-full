from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.affiliate_stats_series_item import AffiliateStatsSeriesItem


T = TypeVar("T", bound="AffiliateStats")


@_attrs_define
class AffiliateStats:
    """
    Attributes:
        days (int):
        since (datetime.date):
        clicks (int):
        first_touches (int):
        signups (int):
        paying_customers (int):
        orders (int): Payments that earned commission in the window.
        conversion_bps (int): Sign-ups per click, in basis points.
        series (list[AffiliateStatsSeriesItem]):
    """

    days: int
    since: datetime.date
    clicks: int
    first_touches: int
    signups: int
    paying_customers: int
    orders: int
    conversion_bps: int
    series: list[AffiliateStatsSeriesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        days = self.days

        since = self.since.isoformat()

        clicks = self.clicks

        first_touches = self.first_touches

        signups = self.signups

        paying_customers = self.paying_customers

        orders = self.orders

        conversion_bps = self.conversion_bps

        series = []
        for series_item_data in self.series:
            series_item = series_item_data.to_dict()
            series.append(series_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "days": days,
                "since": since,
                "clicks": clicks,
                "first_touches": first_touches,
                "signups": signups,
                "paying_customers": paying_customers,
                "orders": orders,
                "conversion_bps": conversion_bps,
                "series": series,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.affiliate_stats_series_item import AffiliateStatsSeriesItem  # noqa: PLC0415

        d = dict(src_dict)
        days = d.pop("days")

        since = datetime.date.fromisoformat(d.pop("since"))

        clicks = d.pop("clicks")

        first_touches = d.pop("first_touches")

        signups = d.pop("signups")

        paying_customers = d.pop("paying_customers")

        orders = d.pop("orders")

        conversion_bps = d.pop("conversion_bps")

        series = []
        _series = d.pop("series")
        for series_item_data in _series:
            series_item = AffiliateStatsSeriesItem.from_dict(series_item_data)

            series.append(series_item)

        affiliate_stats = cls(
            days=days,
            since=since,
            clicks=clicks,
            first_touches=first_touches,
            signups=signups,
            paying_customers=paying_customers,
            orders=orders,
            conversion_bps=conversion_bps,
            series=series,
        )

        affiliate_stats.additional_properties = d
        return affiliate_stats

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
