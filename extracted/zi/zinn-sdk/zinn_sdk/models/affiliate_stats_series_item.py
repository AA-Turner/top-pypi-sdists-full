from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AffiliateStatsSeriesItem")


@_attrs_define
class AffiliateStatsSeriesItem:
    """
    Attributes:
        day (datetime.date):
        clicks (int):
        first_touches (int):
        signups (int):
    """

    day: datetime.date
    clicks: int
    first_touches: int
    signups: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        clicks = self.clicks

        first_touches = self.first_touches

        signups = self.signups

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "clicks": clicks,
                "first_touches": first_touches,
                "signups": signups,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        clicks = d.pop("clicks")

        first_touches = d.pop("first_touches")

        signups = d.pop("signups")

        affiliate_stats_series_item = cls(
            day=day,
            clicks=clicks,
            first_touches=first_touches,
            signups=signups,
        )

        affiliate_stats_series_item.additional_properties = d
        return affiliate_stats_series_item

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
