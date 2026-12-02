from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerMetricsHistorySeriesItemPointsItem")


@_attrs_define
class ComputeServerMetricsHistorySeriesItemPointsItem:
    """
    Attributes:
        at (int): Unix seconds, UTC.
        value (float | None): ⛔ `null` is a gap — the provider had no sample — never zero.
    """

    at: int
    value: float | None

    def to_dict(self) -> dict[str, Any]:
        at = self.at

        value: float | None
        value = self.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "at": at,
                "value": value,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        at = d.pop("at")

        def _parse_value(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        value = _parse_value(d.pop("value"))

        compute_server_metrics_history_series_item_points_item = cls(
            at=at,
            value=value,
        )

        return compute_server_metrics_history_series_item_points_item
