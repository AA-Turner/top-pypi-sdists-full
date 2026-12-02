from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_analytics_report_rows_item_dimensions import SeoAnalyticsReportRowsItemDimensions
    from ..models.seo_analytics_report_rows_item_metrics import SeoAnalyticsReportRowsItemMetrics


T = TypeVar("T", bound="SeoAnalyticsReportRowsItem")


@_attrs_define
class SeoAnalyticsReportRowsItem:
    """
    Attributes:
        dimensions (SeoAnalyticsReportRowsItemDimensions | Unset):
        metrics (SeoAnalyticsReportRowsItemMetrics | Unset):
    """

    dimensions: SeoAnalyticsReportRowsItemDimensions | Unset = UNSET
    metrics: SeoAnalyticsReportRowsItemMetrics | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        dimensions: dict[str, Any] | Unset = UNSET
        if not isinstance(self.dimensions, Unset):
            dimensions = self.dimensions.to_dict()

        metrics: dict[str, Any] | Unset = UNSET
        if not isinstance(self.metrics, Unset):
            metrics = self.metrics.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if dimensions is not UNSET:
            field_dict["dimensions"] = dimensions
        if metrics is not UNSET:
            field_dict["metrics"] = metrics

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_analytics_report_rows_item_dimensions import SeoAnalyticsReportRowsItemDimensions  # noqa: PLC0415
        from ..models.seo_analytics_report_rows_item_metrics import SeoAnalyticsReportRowsItemMetrics  # noqa: PLC0415

        d = dict(src_dict)
        _dimensions = d.pop("dimensions", UNSET)
        dimensions: SeoAnalyticsReportRowsItemDimensions | Unset
        if isinstance(_dimensions, Unset):
            dimensions = UNSET
        else:
            dimensions = SeoAnalyticsReportRowsItemDimensions.from_dict(_dimensions)

        _metrics = d.pop("metrics", UNSET)
        metrics: SeoAnalyticsReportRowsItemMetrics | Unset
        if isinstance(_metrics, Unset):
            metrics = UNSET
        else:
            metrics = SeoAnalyticsReportRowsItemMetrics.from_dict(_metrics)

        seo_analytics_report_rows_item = cls(
            dimensions=dimensions,
            metrics=metrics,
        )

        seo_analytics_report_rows_item.additional_properties = d
        return seo_analytics_report_rows_item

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
