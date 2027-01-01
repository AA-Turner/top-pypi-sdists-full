from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ReadFileInput")


@_attrs_define
class ReadFileInput:
    """Reads a file: a text file a page of lines at a time, a document, an image or an archive whole.

    Attributes:
        path (str): A path relative to `/mnt`, where the jail holds the resources (`root/campaigns/c1/brief.md`) the
            session's own folder (`session/notes.md`) and its attachments, read-only (`attachments/<id>/brief.pdf`): one
            that leads outside them is refused (`outside_resources`).
        offset (int | Unset): A text file: the first line to read, from 1. Default 1.
        limit (int | Unset): A text file: the most lines to read. Default 2000.
    """

    path: str
    offset: int | Unset = UNSET
    limit: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        offset = self.offset

        limit = self.limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "path": path,
            }
        )
        if offset is not UNSET:
            field_dict["offset"] = offset
        if limit is not UNSET:
            field_dict["limit"] = limit

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        offset = d.pop("offset", UNSET)

        limit = d.pop("limit", UNSET)

        read_file_input = cls(
            path=path,
            offset=offset,
            limit=limit,
        )

        read_file_input.additional_properties = d
        return read_file_input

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
