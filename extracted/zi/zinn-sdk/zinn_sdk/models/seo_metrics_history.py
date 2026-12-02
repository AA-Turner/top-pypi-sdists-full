from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_metrics_history_points_item import SeoMetricsHistoryPointsItem


T = TypeVar("T", bound="SeoMetricsHistory")


@_attrs_define
class SeoMetricsHistory:
    """A domain's stored readings, **oldest first** — the series a trend chart plots. Points where the provider had never
    seen the domain carry `not_in_index: true` and null metrics; they are kept rather than dropped so a real gap is
    visible as a gap.

        Attributes:
            fqdn (str):
            points (list[SeoMetricsHistoryPointsItem]):
    """

    fqdn: str
    points: list[SeoMetricsHistoryPointsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        points = []
        for points_item_data in self.points:
            points_item = points_item_data.to_dict()
            points.append(points_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "points": points,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_metrics_history_points_item import SeoMetricsHistoryPointsItem  # noqa: PLC0415

        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        points = []
        _points = d.pop("points")
        for points_item_data in _points:
            points_item = SeoMetricsHistoryPointsItem.from_dict(points_item_data)

            points.append(points_item)

        seo_metrics_history = cls(
            fqdn=fqdn,
            points=points,
        )

        seo_metrics_history.additional_properties = d
        return seo_metrics_history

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
