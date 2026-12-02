from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_analytics_markers_grain import AdsAnalyticsMarkersGrain

if TYPE_CHECKING:
    from ..models.ads_analytics_marker_bucket import AdsAnalyticsMarkerBucket


T = TypeVar("T", bound="AdsAnalyticsMarkers")


@_attrs_define
class AdsAnalyticsMarkers:
    """
    Attributes:
        first_day (datetime.date):
        last_day (datetime.date):
        grain (AdsAnalyticsMarkersGrain):
        currency (str):
        unconverted (list[str]):
        accounts (int):
        narrowed (bool):
        link_days (int):
        buckets (list[AdsAnalyticsMarkerBucket]):
    """

    first_day: datetime.date
    last_day: datetime.date
    grain: AdsAnalyticsMarkersGrain
    currency: str
    unconverted: list[str]
    accounts: int
    narrowed: bool
    link_days: int
    buckets: list[AdsAnalyticsMarkerBucket]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        first_day = self.first_day.isoformat()

        last_day = self.last_day.isoformat()

        grain = self.grain.value

        currency = self.currency

        unconverted = self.unconverted

        accounts = self.accounts

        narrowed = self.narrowed

        link_days = self.link_days

        buckets = []
        for buckets_item_data in self.buckets:
            buckets_item = buckets_item_data.to_dict()
            buckets.append(buckets_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "first_day": first_day,
                "last_day": last_day,
                "grain": grain,
                "currency": currency,
                "unconverted": unconverted,
                "accounts": accounts,
                "narrowed": narrowed,
                "link_days": link_days,
                "buckets": buckets,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_marker_bucket import AdsAnalyticsMarkerBucket  # noqa: PLC0415

        d = dict(src_dict)
        first_day = datetime.date.fromisoformat(d.pop("first_day"))

        last_day = datetime.date.fromisoformat(d.pop("last_day"))

        grain = AdsAnalyticsMarkersGrain(d.pop("grain"))

        currency = d.pop("currency")

        unconverted = cast(list[str], d.pop("unconverted"))

        accounts = d.pop("accounts")

        narrowed = d.pop("narrowed")

        link_days = d.pop("link_days")

        buckets = []
        _buckets = d.pop("buckets")
        for buckets_item_data in _buckets:
            buckets_item = AdsAnalyticsMarkerBucket.from_dict(buckets_item_data)

            buckets.append(buckets_item)

        ads_analytics_markers = cls(
            first_day=first_day,
            last_day=last_day,
            grain=grain,
            currency=currency,
            unconverted=unconverted,
            accounts=accounts,
            narrowed=narrowed,
            link_days=link_days,
            buckets=buckets,
        )

        ads_analytics_markers.additional_properties = d
        return ads_analytics_markers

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
