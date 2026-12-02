from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.compute_server_metrics_history_window import ComputeServerMetricsHistoryWindow

if TYPE_CHECKING:
    from ..models.compute_server_metrics_history_series_item import ComputeServerMetricsHistorySeriesItem


T = TypeVar("T", bound="ComputeServerMetricsHistory")


@_attrs_define
class ComputeServerMetricsHistory:
    """How hard a machine has worked across a window, as the provider stated it. Rates, never counters. Series keys:
    `cpu_percent` (0-100 across all cores), `network_in_bps`, `network_out_bps`, `disk_read_bps`, `disk_write_bps`
    (bytes per second), and two levels read from inside the machine when it reports them: `memory_used_percent` and
    `disk_used_percent` (0-100, root filesystem). Some ranges count traffic once a day: their `step_seconds` is 86400
    and a window under a day has no complete point yet. The answer is cached for one step (60 s to 5 min).

        Attributes:
            window (ComputeServerMetricsHistoryWindow):
            step_seconds (int): The spacing between samples, as the provider answered it.
            series (list[ComputeServerMetricsHistorySeriesItem]): ⛔ A quantity this range does not measure is absent, not
                empty.
    """

    window: ComputeServerMetricsHistoryWindow
    step_seconds: int
    series: list[ComputeServerMetricsHistorySeriesItem]

    def to_dict(self) -> dict[str, Any]:
        window = self.window.value

        step_seconds = self.step_seconds

        series = []
        for series_item_data in self.series:
            series_item = series_item_data.to_dict()
            series.append(series_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "window": window,
                "step_seconds": step_seconds,
                "series": series,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_metrics_history_series_item import ComputeServerMetricsHistorySeriesItem  # noqa: PLC0415

        d = dict(src_dict)
        window = ComputeServerMetricsHistoryWindow(d.pop("window"))

        step_seconds = d.pop("step_seconds")

        series = []
        _series = d.pop("series")
        for series_item_data in _series:
            series_item = ComputeServerMetricsHistorySeriesItem.from_dict(series_item_data)

            series.append(series_item)

        compute_server_metrics_history = cls(
            window=window,
            step_seconds=step_seconds,
            series=series,
        )

        return compute_server_metrics_history
