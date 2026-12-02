from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_analytics_anomaly import AdsAnalyticsAnomaly


T = TypeVar("T", bound="AdsAnalyticsMarkerBucket")


@_attrs_define
class AdsAnalyticsMarkerBucket:
    """
    Attributes:
        bucket (datetime.date):
        zinn (int):
        you (int):
        google (int):
        google_breaks (int):
        anomalies (list[AdsAnalyticsAnomaly]):
    """

    bucket: datetime.date
    zinn: int
    you: int
    google: int
    google_breaks: int
    anomalies: list[AdsAnalyticsAnomaly]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        bucket = self.bucket.isoformat()

        zinn = self.zinn

        you = self.you

        google = self.google

        google_breaks = self.google_breaks

        anomalies = []
        for anomalies_item_data in self.anomalies:
            anomalies_item = anomalies_item_data.to_dict()
            anomalies.append(anomalies_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "bucket": bucket,
                "zinn": zinn,
                "you": you,
                "google": google,
                "google_breaks": google_breaks,
                "anomalies": anomalies,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_anomaly import AdsAnalyticsAnomaly  # noqa: PLC0415

        d = dict(src_dict)
        bucket = datetime.date.fromisoformat(d.pop("bucket"))

        zinn = d.pop("zinn")

        you = d.pop("you")

        google = d.pop("google")

        google_breaks = d.pop("google_breaks")

        anomalies = []
        _anomalies = d.pop("anomalies")
        for anomalies_item_data in _anomalies:
            anomalies_item = AdsAnalyticsAnomaly.from_dict(anomalies_item_data)

            anomalies.append(anomalies_item)

        ads_analytics_marker_bucket = cls(
            bucket=bucket,
            zinn=zinn,
            you=you,
            google=google,
            google_breaks=google_breaks,
            anomalies=anomalies,
        )

        ads_analytics_marker_bucket.additional_properties = d
        return ads_analytics_marker_bucket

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
