from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_mrr_trend_series_item_points_item import AdminMrrTrendSeriesItemPointsItem


T = TypeVar("T", bound="AdminMrrTrendSeriesItem")


@_attrs_define
class AdminMrrTrendSeriesItem:
    """
    Attributes:
        key (str): `total`, a breakdown family key, or `domain_renewals`.
        points (list[AdminMrrTrendSeriesItemPointsItem]):
    """

    key: str
    points: list[AdminMrrTrendSeriesItemPointsItem]

    def to_dict(self) -> dict[str, Any]:
        key = self.key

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
        from ..models.admin_mrr_trend_series_item_points_item import AdminMrrTrendSeriesItemPointsItem  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        points = []
        _points = d.pop("points")
        for points_item_data in _points:
            points_item = AdminMrrTrendSeriesItemPointsItem.from_dict(points_item_data)

            points.append(points_item)

        admin_mrr_trend_series_item = cls(
            key=key,
            points=points,
        )

        return admin_mrr_trend_series_item
