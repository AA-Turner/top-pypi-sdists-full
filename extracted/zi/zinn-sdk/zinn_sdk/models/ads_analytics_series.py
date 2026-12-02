from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsAnalyticsSeries")


@_attrs_define
class AdsAnalyticsSeries:
    """
    Attributes:
        cost_micros (list[int]):
        value_micros (list[int]):
        conversions_milli (list[int]): RECORDED conversions x 1000 (MSALLCONV-FU2): every conversion the network
            recorded, biddable goal or not (Microsoft `AllConversions`, Google `metrics.all_conversions`; a day stored
            before that column read its biddable figure). One per bucket.
        clicks (list[int]):
        impressions (list[int]):
        buckets (list[datetime.date] | Unset):
    """

    cost_micros: list[int]
    value_micros: list[int]
    conversions_milli: list[int]
    clicks: list[int]
    impressions: list[int]
    buckets: list[datetime.date] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cost_micros = self.cost_micros

        value_micros = self.value_micros

        conversions_milli = self.conversions_milli

        clicks = self.clicks

        impressions = self.impressions

        buckets: list[str] | Unset = UNSET
        if not isinstance(self.buckets, Unset):
            buckets = []
            for buckets_item_data in self.buckets:
                buckets_item = buckets_item_data.isoformat()
                buckets.append(buckets_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cost_micros": cost_micros,
                "value_micros": value_micros,
                "conversions_milli": conversions_milli,
                "clicks": clicks,
                "impressions": impressions,
            }
        )
        if buckets is not UNSET:
            field_dict["buckets"] = buckets

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cost_micros = cast(list[int], d.pop("cost_micros"))

        value_micros = cast(list[int], d.pop("value_micros"))

        conversions_milli = cast(list[int], d.pop("conversions_milli"))

        clicks = cast(list[int], d.pop("clicks"))

        impressions = cast(list[int], d.pop("impressions"))

        _buckets = d.pop("buckets", UNSET)
        buckets: list[datetime.date] | Unset = UNSET
        if _buckets is not UNSET:
            buckets = []
            for buckets_item_data in _buckets:
                buckets_item = datetime.date.fromisoformat(buckets_item_data)

                buckets.append(buckets_item)

        ads_analytics_series = cls(
            cost_micros=cost_micros,
            value_micros=value_micros,
            conversions_milli=conversions_milli,
            clicks=clicks,
            impressions=impressions,
            buckets=buckets,
        )

        ads_analytics_series.additional_properties = d
        return ads_analytics_series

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
