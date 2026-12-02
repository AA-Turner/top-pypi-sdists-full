from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.ads_saved_view_chart_board import AdsSavedViewChartBoard
from ..models.ads_saved_view_chart_metric import AdsSavedViewChartMetric
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsSavedViewChart")


@_attrs_define
class AdsSavedViewChart:
    """
    Attributes:
        metric (AdsSavedViewChartMetric | Unset):
        board (AdsSavedViewChartBoard | Unset):
    """

    metric: AdsSavedViewChartMetric | Unset = UNSET
    board: AdsSavedViewChartBoard | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        metric: str | Unset = UNSET
        if not isinstance(self.metric, Unset):
            metric = self.metric.value

        board: str | Unset = UNSET
        if not isinstance(self.board, Unset):
            board = self.board.value

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if metric is not UNSET:
            field_dict["metric"] = metric
        if board is not UNSET:
            field_dict["board"] = board

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _metric = d.pop("metric", UNSET)
        metric: AdsSavedViewChartMetric | Unset
        if isinstance(_metric, Unset):
            metric = UNSET
        else:
            metric = AdsSavedViewChartMetric(_metric)

        _board = d.pop("board", UNSET)
        board: AdsSavedViewChartBoard | Unset
        if isinstance(_board, Unset):
            board = UNSET
        else:
            board = AdsSavedViewChartBoard(_board)

        ads_saved_view_chart = cls(
            metric=metric,
            board=board,
        )

        return ads_saved_view_chart
