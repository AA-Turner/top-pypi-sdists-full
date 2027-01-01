from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ToolSearch")


@_attrs_define
class ToolSearch:
    """What to find tools for.

    Attributes:
        query (str): What the tools are for, in a sentence.
        toolkits (list[str] | Unset): Only these toolkits' tools.
    """

    query: str
    toolkits: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        query = self.query

        toolkits: list[str] | Unset = UNSET
        if not isinstance(self.toolkits, Unset):
            toolkits = self.toolkits

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "query": query,
            }
        )
        if toolkits is not UNSET:
            field_dict["toolkits"] = toolkits

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        query = d.pop("query")

        toolkits = cast(list[str], d.pop("toolkits", UNSET))

        tool_search = cls(
            query=query,
            toolkits=toolkits,
        )

        tool_search.additional_properties = d
        return tool_search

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
