from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCacheHealthComponentRow")


@_attrs_define
class SiteCacheHealthComponentRow:
    """
    Attributes:
        component (str | Unset): `plugin:<slug>`, `theme:<slug>`, `mu-plugin:<file>` or `core`.
        misses (int | Unset):
        count (int | Unset):
        max_ms (float | Unset):
    """

    component: str | Unset = UNSET
    misses: int | Unset = UNSET
    count: int | Unset = UNSET
    max_ms: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        component = self.component

        misses = self.misses

        count = self.count

        max_ms = self.max_ms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if component is not UNSET:
            field_dict["component"] = component
        if misses is not UNSET:
            field_dict["misses"] = misses
        if count is not UNSET:
            field_dict["count"] = count
        if max_ms is not UNSET:
            field_dict["max_ms"] = max_ms

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        component = d.pop("component", UNSET)

        misses = d.pop("misses", UNSET)

        count = d.pop("count", UNSET)

        max_ms = d.pop("max_ms", UNSET)

        site_cache_health_component_row = cls(
            component=component,
            misses=misses,
            count=count,
            max_ms=max_ms,
        )

        site_cache_health_component_row.additional_properties = d
        return site_cache_health_component_row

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
