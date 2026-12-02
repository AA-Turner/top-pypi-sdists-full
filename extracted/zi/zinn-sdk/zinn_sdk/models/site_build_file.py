from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteBuildFile")


@_attrs_define
class SiteBuildFile:
    """
    Attributes:
        path (str): Relative path inside the generated site, e.g. `index.html`.
        content (str): The file's complete new contents. May be empty.
    """

    path: str
    content: str

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        content = self.content

        field_dict: dict[str, Any] = {}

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

        site_build_file = cls(
            path=path,
            content=content,
        )

        return site_build_file
