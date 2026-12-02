from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_analytics_anomaly_direction import AdsAnalyticsAnomalyDirection
from ..models.ads_analytics_anomaly_metric import AdsAnalyticsAnomalyMetric

if TYPE_CHECKING:
    from ..models.ads_analytics_marker_counts import AdsAnalyticsMarkerCounts


T = TypeVar("T", bound="AdsAnalyticsAnomaly")


@_attrs_define
class AdsAnalyticsAnomaly:
    """
    Attributes:
        day (datetime.date):
        metric (AdsAnalyticsAnomalyMetric):
        direction (AdsAnalyticsAnomalyDirection):
        value (int):
        expected (int): The mean of the baseline days.
        change_pct (int):
        linked (AdsAnalyticsMarkerCounts):
        linked_first_day (datetime.date):
        linked_last_day (datetime.date):
    """

    day: datetime.date
    metric: AdsAnalyticsAnomalyMetric
    direction: AdsAnalyticsAnomalyDirection
    value: int
    expected: int
    change_pct: int
    linked: AdsAnalyticsMarkerCounts
    linked_first_day: datetime.date
    linked_last_day: datetime.date
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        metric = self.metric.value

        direction = self.direction.value

        value = self.value

        expected = self.expected

        change_pct = self.change_pct

        linked = self.linked.to_dict()

        linked_first_day = self.linked_first_day.isoformat()

        linked_last_day = self.linked_last_day.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "metric": metric,
                "direction": direction,
                "value": value,
                "expected": expected,
                "change_pct": change_pct,
                "linked": linked,
                "linked_first_day": linked_first_day,
                "linked_last_day": linked_last_day,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_marker_counts import AdsAnalyticsMarkerCounts  # noqa: PLC0415

        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        metric = AdsAnalyticsAnomalyMetric(d.pop("metric"))

        direction = AdsAnalyticsAnomalyDirection(d.pop("direction"))

        value = d.pop("value")

        expected = d.pop("expected")

        change_pct = d.pop("change_pct")

        linked = AdsAnalyticsMarkerCounts.from_dict(d.pop("linked"))

        linked_first_day = datetime.date.fromisoformat(d.pop("linked_first_day"))

        linked_last_day = datetime.date.fromisoformat(d.pop("linked_last_day"))

        ads_analytics_anomaly = cls(
            day=day,
            metric=metric,
            direction=direction,
            value=value,
            expected=expected,
            change_pct=change_pct,
            linked=linked,
            linked_first_day=linked_first_day,
            linked_last_day=linked_last_day,
        )

        ads_analytics_anomaly.additional_properties = d
        return ads_analytics_anomaly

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
