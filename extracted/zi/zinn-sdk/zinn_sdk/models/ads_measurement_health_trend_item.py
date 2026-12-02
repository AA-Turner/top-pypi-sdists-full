from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdsMeasurementHealthTrendItem")


@_attrs_define
class AdsMeasurementHealthTrendItem:
    """
    Attributes:
        day (datetime.date):
        score_bp (int):
    """

    day: datetime.date
    score_bp: int

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        score_bp = self.score_bp

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "day": day,
                "score_bp": score_bp,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        score_bp = d.pop("score_bp")

        ads_measurement_health_trend_item = cls(
            day=day,
            score_bp=score_bp,
        )

        return ads_measurement_health_trend_item
