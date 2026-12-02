from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.compute_server_metrics_history_series_item_key import ComputeServerMetricsHistorySeriesItemKey

if TYPE_CHECKING:
    from ..models.compute_server_metrics_history_series_item_points_item import (
        ComputeServerMetricsHistorySeriesItemPointsItem,
    )


T = TypeVar("T", bound="ComputeServerMetricsHistorySeriesItem")


@_attrs_define
class ComputeServerMetricsHistorySeriesItem:
    """
    Attributes:
        key (ComputeServerMetricsHistorySeriesItemKey):
        points (list[ComputeServerMetricsHistorySeriesItemPointsItem]):
    """

    key: ComputeServerMetricsHistorySeriesItemKey
    points: list[ComputeServerMetricsHistorySeriesItemPointsItem]

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        points = []
        for points_item_data in self.points:
            points_item = points_item_data.to_dict()
            points.append(points_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "points": points,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_metrics_history_series_item_points_item import (
            ComputeServerMetricsHistorySeriesItemPointsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        key = ComputeServerMetricsHistorySeriesItemKey(d.pop("key"))

        points = []
        _points = d.pop("points")
        for points_item_data in _points:
            points_item = ComputeServerMetricsHistorySeriesItemPointsItem.from_dict(points_item_data)

            points.append(points_item)

        compute_server_metrics_history_series_item = cls(
            key=key,
            points=points,
        )

        return compute_server_metrics_history_series_item
