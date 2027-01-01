from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MemorySearch")


@_attrs_define
class MemorySearch:
    """A semantic search of the workspace's memories.

    Attributes:
        query (str): What to find, by meaning.
        project_id (str | Unset): A node's ID: its entity's prefix and a UUIDv7.
        limit (int | Unset): At most this many memories, the nearest. Default: 10.
    """

    query: str
    project_id: str | Unset = UNSET
    limit: int | Unset = 10
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        query = self.query

        project_id = self.project_id

        limit = self.limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "query": query,
            }
        )
        if project_id is not UNSET:
            field_dict["projectId"] = project_id
        if limit is not UNSET:
            field_dict["limit"] = limit

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        query = d.pop("query")

        project_id = d.pop("projectId", UNSET)

        limit = d.pop("limit", UNSET)

        memory_search = cls(
            query=query,
            project_id=project_id,
            limit=limit,
        )

        memory_search.additional_properties = d
        return memory_search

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
