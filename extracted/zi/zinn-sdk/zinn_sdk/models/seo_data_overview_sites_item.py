from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_data_overview_sites_item_metrics_item import SeoDataOverviewSitesItemMetricsItem


T = TypeVar("T", bound="SeoDataOverviewSitesItem")


@_attrs_define
class SeoDataOverviewSitesItem:
    """
    Attributes:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site (str):
        site_url (str):
        paused (list[str]): The sources (keys) whose checks are paused for this site.
        paused_names (list[str]): The same paused sources by the vendor's own name (Open PageRank), in the same order,
            for display; a brand name is never translated.
        metrics (list[SeoDataOverviewSitesItemMetricsItem]):
    """

    connection_id: UUID
    site: str
    site_url: str
    paused: list[str]
    paused_names: list[str]
    metrics: list[SeoDataOverviewSitesItemMetricsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        site = self.site

        site_url = self.site_url

        paused = self.paused

        paused_names = self.paused_names

        metrics = []
        for metrics_item_data in self.metrics:
            metrics_item = metrics_item_data.to_dict()
            metrics.append(metrics_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "site": site,
                "site_url": site_url,
                "paused": paused,
                "paused_names": paused_names,
                "metrics": metrics,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_data_overview_sites_item_metrics_item import SeoDataOverviewSitesItemMetricsItem  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        site = d.pop("site")

        site_url = d.pop("site_url")

        paused = cast(list[str], d.pop("paused"))

        paused_names = cast(list[str], d.pop("paused_names"))

        metrics = []
        _metrics = d.pop("metrics")
        for metrics_item_data in _metrics:
            metrics_item = SeoDataOverviewSitesItemMetricsItem.from_dict(metrics_item_data)

            metrics.append(metrics_item)

        seo_data_overview_sites_item = cls(
            connection_id=connection_id,
            site=site,
            site_url=site_url,
            paused=paused,
            paused_names=paused_names,
            metrics=metrics,
        )

        seo_data_overview_sites_item.additional_properties = d
        return seo_data_overview_sites_item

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
