from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_data_history_series import SeoDataHistorySeries


T = TypeVar("T", bound="SeoDataHistory")


@_attrs_define
class SeoDataHistory:
    """
    Attributes:
        source (str):
        metric (str):
        attribution (str):
        attribution_url (str):
        series (SeoDataHistorySeries): `{domain: [{date, value}]}`, oldest first.
    """

    source: str
    metric: str
    attribution: str
    attribution_url: str
    series: SeoDataHistorySeries
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source

        metric = self.metric

        attribution = self.attribution

        attribution_url = self.attribution_url

        series = self.series.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "metric": metric,
                "attribution": attribution,
                "attribution_url": attribution_url,
                "series": series,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_data_history_series import SeoDataHistorySeries  # noqa: PLC0415

        d = dict(src_dict)
        source = d.pop("source")

        metric = d.pop("metric")

        attribution = d.pop("attribution")

        attribution_url = d.pop("attribution_url")

        series = SeoDataHistorySeries.from_dict(d.pop("series"))

        seo_data_history = cls(
            source=source,
            metric=metric,
            attribution=attribution,
            attribution_url=attribution_url,
            series=series,
        )

        seo_data_history.additional_properties = d
        return seo_data_history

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
