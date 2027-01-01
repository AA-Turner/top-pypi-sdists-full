from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="BinaryReadResult")


@_attrs_define
class BinaryReadResult:
    """Any other file, whole (10 MiB at most: `file_too_large` past it): its
    media type, from its name's extension (`application/octet-stream` when
    unknown), and its bytes. Any service's answer with a `mediaType` beside
    base64 `data` is media, which the MCP server gives its AI client as an
    image or an embedded resource.

        Attributes:
            ok (bool):
            media_type (str):
            size (int): The file's size, in bytes.
            data (str):
    """

    ok: bool
    media_type: str
    size: int
    data: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        media_type = self.media_type

        size = self.size

        data = self.data

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ok": ok,
                "mediaType": media_type,
                "size": size,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ok = d.pop("ok")

        media_type = d.pop("mediaType")

        size = d.pop("size")

        data = d.pop("data")

        binary_read_result = cls(
            ok=ok,
            media_type=media_type,
            size=size,
            data=data,
        )

        binary_read_result.additional_properties = d
        return binary_read_result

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
