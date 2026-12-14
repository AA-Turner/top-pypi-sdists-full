from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.zinn_hub_direct_publish_page_items_item_metrics_source import (
    ZinnHubDirectPublishPageItemsItemMetricsSource,
)

T = TypeVar("T", bound="ZinnHubDirectPublishPageItemsItemMetrics")


@_attrs_define
class ZinnHubDirectPublishPageItemsItemMetrics:
    """
    Attributes:
        dr (int | None): Authority 0-100 = DataForSEO domain rank / 10. NOT Ahrefs DR; label it from source.
        source (ZinnHubDirectPublishPageItemsItemMetricsSource): Vendor the metrics come from. Label dr as e.g.
            Authority (DataForSEO).
        monthly_traffic (int | None):
        spam_score (int | None):
        measured_at (datetime.datetime | None):
    """

    dr: int | None
    source: ZinnHubDirectPublishPageItemsItemMetricsSource
    monthly_traffic: int | None
    spam_score: int | None
    measured_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        dr: int | None
        dr = self.dr

        source = self.source.value

        monthly_traffic: int | None
        monthly_traffic = self.monthly_traffic

        spam_score: int | None
        spam_score = self.spam_score

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "dr": dr,
                "source": source,
                "monthly_traffic": monthly_traffic,
                "spam_score": spam_score,
                "measured_at": measured_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_dr(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        dr = _parse_dr(d.pop("dr"))

        source = ZinnHubDirectPublishPageItemsItemMetricsSource(d.pop("source"))

        def _parse_monthly_traffic(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_traffic = _parse_monthly_traffic(d.pop("monthly_traffic"))

        def _parse_spam_score(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        spam_score = _parse_spam_score(d.pop("spam_score"))

        def _parse_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        measured_at = _parse_measured_at(d.pop("measured_at"))

        zinn_hub_direct_publish_page_items_item_metrics = cls(
            dr=dr,
            source=source,
            monthly_traffic=monthly_traffic,
            spam_score=spam_score,
            measured_at=measured_at,
        )

        zinn_hub_direct_publish_page_items_item_metrics.additional_properties = d
        return zinn_hub_direct_publish_page_items_item_metrics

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
