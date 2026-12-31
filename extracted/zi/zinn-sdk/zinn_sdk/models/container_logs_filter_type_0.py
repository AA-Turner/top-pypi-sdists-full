from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ContainerLogsFilterType0")


@_attrs_define
class ContainerLogsFilterType0:
    """Null unless `q`, `errors`, `since` or `until` was given.

    Attributes:
        searched_lines (int): The lines read in all pods.
        matched_lines (int): How many of them match.
    """

    searched_lines: int
    matched_lines: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        searched_lines = self.searched_lines

        matched_lines = self.matched_lines

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "searched_lines": searched_lines,
                "matched_lines": matched_lines,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        searched_lines = d.pop("searched_lines")

        matched_lines = d.pop("matched_lines")

        container_logs_filter_type_0 = cls(
            searched_lines=searched_lines,
            matched_lines=matched_lines,
        )

        container_logs_filter_type_0.additional_properties = d
        return container_logs_filter_type_0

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
