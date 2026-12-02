from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_score_row_expected_direction import AdsScoreRowExpectedDirection
from ..models.ads_score_row_expected_metric import AdsScoreRowExpectedMetric

T = TypeVar("T", bound="AdsScoreRowExpected")


@_attrs_define
class AdsScoreRowExpected:
    """
    Attributes:
        metric (AdsScoreRowExpectedMetric):
        direction (AdsScoreRowExpectedDirection):
        size_pct (int):
        harm_pct (int):
        window_days (int):
    """

    metric: AdsScoreRowExpectedMetric
    direction: AdsScoreRowExpectedDirection
    size_pct: int
    harm_pct: int
    window_days: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        metric = self.metric.value

        direction = self.direction.value

        size_pct = self.size_pct

        harm_pct = self.harm_pct

        window_days = self.window_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "metric": metric,
                "direction": direction,
                "size_pct": size_pct,
                "harm_pct": harm_pct,
                "window_days": window_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        metric = AdsScoreRowExpectedMetric(d.pop("metric"))

        direction = AdsScoreRowExpectedDirection(d.pop("direction"))

        size_pct = d.pop("size_pct")

        harm_pct = d.pop("harm_pct")

        window_days = d.pop("window_days")

        ads_score_row_expected = cls(
            metric=metric,
            direction=direction,
            size_pct=size_pct,
            harm_pct=harm_pct,
            window_days=window_days,
        )

        ads_score_row_expected.additional_properties = d
        return ads_score_row_expected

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
