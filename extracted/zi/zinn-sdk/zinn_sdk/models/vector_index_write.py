from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.vector_index_write_metric import VectorIndexWriteMetric
from ..types import UNSET, Unset

T = TypeVar("T", bound="VectorIndexWrite")


@_attrs_define
class VectorIndexWrite:
    """
    Attributes:
        name (str):
        dimension (int):
        metric (VectorIndexWriteMetric | Unset):  Default: VectorIndexWriteMetric.COSINE.
    """

    name: str
    dimension: int
    metric: VectorIndexWriteMetric | Unset = VectorIndexWriteMetric.COSINE
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        dimension = self.dimension

        metric: str | Unset = UNSET
        if not isinstance(self.metric, Unset):
            metric = self.metric.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "dimension": dimension,
            }
        )
        if metric is not UNSET:
            field_dict["metric"] = metric

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        dimension = d.pop("dimension")

        _metric = d.pop("metric", UNSET)
        metric: VectorIndexWriteMetric | Unset
        if isinstance(_metric, Unset):
            metric = UNSET
        else:
            metric = VectorIndexWriteMetric(_metric)

        vector_index_write = cls(
            name=name,
            dimension=dimension,
            metric=metric,
        )

        vector_index_write.additional_properties = d
        return vector_index_write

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
