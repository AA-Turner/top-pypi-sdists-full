from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.visibility_metric_history_point_series_additional_property import (
        VisibilityMetricHistoryPointSeriesAdditionalProperty,
    )


T = TypeVar("T", bound="VisibilityMetricHistoryPointSeries")


@_attrs_define
class VisibilityMetricHistoryPointSeries:
    """Brand mentions only: phrase key to its counts in this run (total, positive, neutral, negative); empty for the other
    tools.

    """

    additional_properties: dict[str, VisibilityMetricHistoryPointSeriesAdditionalProperty] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visibility_metric_history_point_series_additional_property import (
            VisibilityMetricHistoryPointSeriesAdditionalProperty,  # noqa: PLC0415
        )

        d = dict(src_dict)
        visibility_metric_history_point_series = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = VisibilityMetricHistoryPointSeriesAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        visibility_metric_history_point_series.additional_properties = additional_properties
        return visibility_metric_history_point_series

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> VisibilityMetricHistoryPointSeriesAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: VisibilityMetricHistoryPointSeriesAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
