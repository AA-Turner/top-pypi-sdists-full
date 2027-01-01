from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TextReadResult")


@_attrs_define
class TextReadResult:
    """A page of a text file (UTF-8, no NUL byte): at most `limit` lines and
    1 MiB, whole lines but one longer than 1 MiB, cut (`truncated`). The
    next page starts at `offset + lines`, while that is not past `totalLines`.

        Attributes:
            ok (bool):
            content (str):
            offset (int): The page's first line, from 1.
            lines (int): The lines in the page.
            total_lines (int): The lines in the file.
            truncated (bool | Unset): The page's one line was over 1 MiB, and is cut there.
    """

    ok: bool
    content: str
    offset: int
    lines: int
    total_lines: int
    truncated: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        content = self.content

        offset = self.offset

        lines = self.lines

        total_lines = self.total_lines

        truncated = self.truncated

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ok": ok,
                "content": content,
                "offset": offset,
                "lines": lines,
                "totalLines": total_lines,
            }
        )
        if truncated is not UNSET:
            field_dict["truncated"] = truncated

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ok = d.pop("ok")

        content = d.pop("content")

        offset = d.pop("offset")

        lines = d.pop("lines")

        total_lines = d.pop("totalLines")

        truncated = d.pop("truncated", UNSET)

        text_read_result = cls(
            ok=ok,
            content=content,
            offset=offset,
            lines=lines,
            total_lines=total_lines,
            truncated=truncated,
        )

        text_read_result.additional_properties = d
        return text_read_result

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
