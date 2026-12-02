from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LogSourcesLimits")


@_attrs_define
class LogSourcesLimits:
    """The server's hard bounds, published so the console can refuse an out-of-range request before making it rather than
    after.

        Attributes:
            max_query_hours (int):
            max_export_hours (int):
            max_query_rows (int):
            max_export_rows (int):
            max_contains (int):
    """

    max_query_hours: int
    max_export_hours: int
    max_query_rows: int
    max_export_rows: int
    max_contains: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        max_query_hours = self.max_query_hours

        max_export_hours = self.max_export_hours

        max_query_rows = self.max_query_rows

        max_export_rows = self.max_export_rows

        max_contains = self.max_contains

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "max_query_hours": max_query_hours,
                "max_export_hours": max_export_hours,
                "max_query_rows": max_query_rows,
                "max_export_rows": max_export_rows,
                "max_contains": max_contains,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        max_query_hours = d.pop("max_query_hours")

        max_export_hours = d.pop("max_export_hours")

        max_query_rows = d.pop("max_query_rows")

        max_export_rows = d.pop("max_export_rows")

        max_contains = d.pop("max_contains")

        log_sources_limits = cls(
            max_query_hours=max_query_hours,
            max_export_hours=max_export_hours,
            max_query_rows=max_query_rows,
            max_export_rows=max_export_rows,
            max_contains=max_contains,
        )

        log_sources_limits.additional_properties = d
        return log_sources_limits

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
