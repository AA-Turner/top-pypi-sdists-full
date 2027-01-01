from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="WriteFileInput")


@_attrs_define
class WriteFileInput:
    """Writes a whole text file, making its folders: the last write wins.

    Attributes:
        path (str): A path relative to `/mnt`, where the jail holds the resources (`root/campaigns/c1/brief.md`) the
            session's own folder (`session/notes.md`) and its attachments, read-only (`attachments/<id>/brief.pdf`): one
            that leads outside them is refused (`outside_resources`).
        content (str): At most 4 MiB.
    """

    path: str
    content: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        content = self.content

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "path": path,
                "content": content,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        content = d.pop("content")

        write_file_input = cls(
            path=path,
            content=content,
        )

        write_file_input.additional_properties = d
        return write_file_input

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
