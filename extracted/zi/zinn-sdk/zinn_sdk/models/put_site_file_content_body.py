from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="PutSiteFileContentBody")


@_attrs_define
class PutSiteFileContentBody:
    """
    Attributes:
        path (str):
        content (str): The whole new content, UTF-8.
        subdomain (str | Unset): Write into this subdomain's folder (its full name) instead of the main site's.
        expected_sha256 (str | Unset): The `sha256` the file had when read.
    """

    path: str
    content: str
    subdomain: str | Unset = UNSET
    expected_sha256: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        content = self.content

        subdomain = self.subdomain

        expected_sha256 = self.expected_sha256

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "path": path,
                "content": content,
            }
        )
        if subdomain is not UNSET:
            field_dict["subdomain"] = subdomain
        if expected_sha256 is not UNSET:
            field_dict["expected_sha256"] = expected_sha256

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        content = d.pop("content")

        subdomain = d.pop("subdomain", UNSET)

        expected_sha256 = d.pop("expected_sha256", UNSET)

        put_site_file_content_body = cls(
            path=path,
            content=content,
            subdomain=subdomain,
            expected_sha256=expected_sha256,
        )

        return put_site_file_content_body
