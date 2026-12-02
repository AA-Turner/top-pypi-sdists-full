from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_data_overview_sites_item_metrics_item_better import SeoDataOverviewSitesItemMetricsItemBetter

T = TypeVar("T", bound="SeoDataOverviewSitesItemMetricsItem")


@_attrs_define
class SeoDataOverviewSitesItemMetricsItem:
    """
    Attributes:
        source (str):
        metric (str):
        name (str): The metric's English name. A vendor's own metric name (Domain Rating) is shown as it is; a generic
            one (Referring domains) is shown from the screen's own translated catalogue, keyed by `metric`.
        vendor_name (str): The vendor's name (Open PageRank), filled verbatim into a translated generic label such as
            "{vendor} position", so a brand is never translated.
        better (SeoDataOverviewSitesItemMetricsItemBetter):
        attribution (str):
        value (None | str):
        on (datetime.date):
        previous (None | str):
    """

    source: str
    metric: str
    name: str
    vendor_name: str
    better: SeoDataOverviewSitesItemMetricsItemBetter
    attribution: str
    value: None | str
    on: datetime.date
    previous: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source

        metric = self.metric

        name = self.name

        vendor_name = self.vendor_name

        better = self.better.value

        attribution = self.attribution

        value: None | str
        value = self.value

        on = self.on.isoformat()

        previous: None | str
        previous = self.previous

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "metric": metric,
                "name": name,
                "vendor_name": vendor_name,
                "better": better,
                "attribution": attribution,
                "value": value,
                "on": on,
                "previous": previous,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source = d.pop("source")

        metric = d.pop("metric")

        name = d.pop("name")

        vendor_name = d.pop("vendor_name")

        better = SeoDataOverviewSitesItemMetricsItemBetter(d.pop("better"))

        attribution = d.pop("attribution")

        def _parse_value(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        value = _parse_value(d.pop("value"))

        on = datetime.date.fromisoformat(d.pop("on"))

        def _parse_previous(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        previous = _parse_previous(d.pop("previous"))

        seo_data_overview_sites_item_metrics_item = cls(
            source=source,
            metric=metric,
            name=name,
            vendor_name=vendor_name,
            better=better,
            attribution=attribution,
            value=value,
            on=on,
            previous=previous,
        )

        seo_data_overview_sites_item_metrics_item.additional_properties = d
        return seo_data_overview_sites_item_metrics_item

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
