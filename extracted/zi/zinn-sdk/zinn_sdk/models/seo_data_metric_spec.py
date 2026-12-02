from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_data_metric_spec_better import SeoDataMetricSpecBetter
from ..models.seo_data_metric_spec_kind import SeoDataMetricSpecKind

T = TypeVar("T", bound="SeoDataMetricSpec")


@_attrs_define
class SeoDataMetricSpec:
    """
    Attributes:
        key (str):
        name (str): The vendor's own name for the metric.
        better (SeoDataMetricSpecBetter):
        kind (SeoDataMetricSpecKind):
    """

    key: str
    name: str
    better: SeoDataMetricSpecBetter
    kind: SeoDataMetricSpecKind
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        name = self.name

        better = self.better.value

        kind = self.kind.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "name": name,
                "better": better,
                "kind": kind,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        name = d.pop("name")

        better = SeoDataMetricSpecBetter(d.pop("better"))

        kind = SeoDataMetricSpecKind(d.pop("kind"))

        seo_data_metric_spec = cls(
            key=key,
            name=name,
            better=better,
            kind=kind,
        )

        seo_data_metric_spec.additional_properties = d
        return seo_data_metric_spec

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
