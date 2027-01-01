from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="NewFile")


@_attrs_define
class NewFile:
    """A file sent with a message: its bytes, base64 in JSON. Its type is one of
    the model's blocks (PDF, PNG, JPEG, GIF, WebP, CSV, Word, Excel, HTML,
    plain text, Markdown) or of what only the agent's commands open (JSON,
    XML, YAML, zip, PowerPoint), 415 otherwise. Images at most
    3.75 MB, office documents and text at most 4.5 MB, the rest at most
    10 MB (Bedrock's limits, 413 past them); another type answers 415.

        Attributes:
            name (str): A file's name as the person gave it: a base name, never a path (no `/`,
                nor `.` or `..` alone).
            media_type (str):
            data (str):
    """

    name: str
    media_type: str
    data: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        media_type = self.media_type

        data = self.data

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "mediaType": media_type,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        media_type = d.pop("mediaType")

        data = d.pop("data")

        new_file = cls(
            name=name,
            media_type=media_type,
            data=data,
        )

        new_file.additional_properties = d
        return new_file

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
