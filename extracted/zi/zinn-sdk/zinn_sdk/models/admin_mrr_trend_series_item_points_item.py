from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminMrrTrendSeriesItemPointsItem")


@_attrs_define
class AdminMrrTrendSeriesItemPointsItem:
    """
    Attributes:
        day (datetime.date):
        usd_minor (int | None):
        gbp_minor (int | None):
        subscriptions (int):
        customers (int):
        trials (int):
    """

    day: datetime.date
    usd_minor: int | None
    gbp_minor: int | None
    subscriptions: int
    customers: int
    trials: int

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        usd_minor: int | None
        usd_minor = self.usd_minor

        gbp_minor: int | None
        gbp_minor = self.gbp_minor

        subscriptions = self.subscriptions

        customers = self.customers

        trials = self.trials

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "day": day,
                "usd_minor": usd_minor,
                "gbp_minor": gbp_minor,
                "subscriptions": subscriptions,
                "customers": customers,
                "trials": trials,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        def _parse_usd_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        usd_minor = _parse_usd_minor(d.pop("usd_minor"))

        def _parse_gbp_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        gbp_minor = _parse_gbp_minor(d.pop("gbp_minor"))

        subscriptions = d.pop("subscriptions")

        customers = d.pop("customers")

        trials = d.pop("trials")

        admin_mrr_trend_series_item_points_item = cls(
            day=day,
            usd_minor=usd_minor,
            gbp_minor=gbp_minor,
            subscriptions=subscriptions,
            customers=customers,
            trials=trials,
        )

        return admin_mrr_trend_series_item_points_item
