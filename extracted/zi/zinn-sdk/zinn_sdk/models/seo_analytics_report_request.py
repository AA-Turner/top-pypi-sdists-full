from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_analytics_report_request_dimensions_item import SeoAnalyticsReportRequestDimensionsItem
from ..models.seo_analytics_report_request_metrics_item import SeoAnalyticsReportRequestMetricsItem
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_analytics_report_request_date_ranges_item import SeoAnalyticsReportRequestDateRangesItem


T = TypeVar("T", bound="SeoAnalyticsReportRequest")


@_attrs_define
class SeoAnalyticsReportRequest:
    """
    Attributes:
        date_ranges (list[SeoAnalyticsReportRequestDateRangesItem]):
        metrics (list[SeoAnalyticsReportRequestMetricsItem]): `totalAdRevenue`, `publisherAdClicks` and
            `publisherAdImpressions` are filled when the property is linked to AdSense (zs-711).
        dimensions (list[SeoAnalyticsReportRequestDimensionsItem] | Unset):
        channel (str | Unset): e.g. Organic Search.
        ai_referrals (bool | Unset): Only sessions an AI assistant sent (ChatGPT, Perplexity, Gemini, Copilot, Claude,
            DeepSeek, Meta AI), matched on `sessionSource` by one fixed pattern (zs-708). Replaces `channel`. Default:
            False.
        limit (int | Unset):  Default: 1000.
        offset (int | Unset):  Default: 0.
    """

    date_ranges: list[SeoAnalyticsReportRequestDateRangesItem]
    metrics: list[SeoAnalyticsReportRequestMetricsItem]
    dimensions: list[SeoAnalyticsReportRequestDimensionsItem] | Unset = UNSET
    channel: str | Unset = UNSET
    ai_referrals: bool | Unset = False
    limit: int | Unset = 1000
    offset: int | Unset = 0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        date_ranges = []
        for date_ranges_item_data in self.date_ranges:
            date_ranges_item = date_ranges_item_data.to_dict()
            date_ranges.append(date_ranges_item)

        metrics = []
        for metrics_item_data in self.metrics:
            metrics_item = metrics_item_data.value
            metrics.append(metrics_item)

        dimensions: list[str] | Unset = UNSET
        if not isinstance(self.dimensions, Unset):
            dimensions = []
            for dimensions_item_data in self.dimensions:
                dimensions_item = dimensions_item_data.value
                dimensions.append(dimensions_item)

        channel = self.channel

        ai_referrals = self.ai_referrals

        limit = self.limit

        offset = self.offset

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "dateRanges": date_ranges,
                "metrics": metrics,
            }
        )
        if dimensions is not UNSET:
            field_dict["dimensions"] = dimensions
        if channel is not UNSET:
            field_dict["channel"] = channel
        if ai_referrals is not UNSET:
            field_dict["ai_referrals"] = ai_referrals
        if limit is not UNSET:
            field_dict["limit"] = limit
        if offset is not UNSET:
            field_dict["offset"] = offset

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_analytics_report_request_date_ranges_item import SeoAnalyticsReportRequestDateRangesItem  # noqa: PLC0415

        d = dict(src_dict)
        date_ranges = []
        _date_ranges = d.pop("dateRanges")
        for date_ranges_item_data in _date_ranges:
            date_ranges_item = SeoAnalyticsReportRequestDateRangesItem.from_dict(date_ranges_item_data)

            date_ranges.append(date_ranges_item)

        metrics = []
        _metrics = d.pop("metrics")
        for metrics_item_data in _metrics:
            metrics_item = SeoAnalyticsReportRequestMetricsItem(metrics_item_data)

            metrics.append(metrics_item)

        _dimensions = d.pop("dimensions", UNSET)
        dimensions: list[SeoAnalyticsReportRequestDimensionsItem] | Unset = UNSET
        if _dimensions is not UNSET:
            dimensions = []
            for dimensions_item_data in _dimensions:
                dimensions_item = SeoAnalyticsReportRequestDimensionsItem(dimensions_item_data)

                dimensions.append(dimensions_item)

        channel = d.pop("channel", UNSET)

        ai_referrals = d.pop("ai_referrals", UNSET)

        limit = d.pop("limit", UNSET)

        offset = d.pop("offset", UNSET)

        seo_analytics_report_request = cls(
            date_ranges=date_ranges,
            metrics=metrics,
            dimensions=dimensions,
            channel=channel,
            ai_referrals=ai_referrals,
            limit=limit,
            offset=offset,
        )

        seo_analytics_report_request.additional_properties = d
        return seo_analytics_report_request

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
