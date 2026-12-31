from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="RestoreSiteFileVersionBody")


@_attrs_define
class RestoreSiteFileVersionBody:
    """
    Attributes:
        path (str):
        version (str): The `id` from `listSiteFileVersions`.
        expected_sha256 (str | Unset): The `sha256` the file had when read.
        subdomain (str | Unset): Restore into this subdomain's folder (its full name) instead of the main site's.
    """

    path: str
    version: str
    expected_sha256: str | Unset = UNSET
    subdomain: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        version = self.version

        expected_sha256 = self.expected_sha256

        subdomain = self.subdomain

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "path": path,
                "version": version,
            }
        )
        if expected_sha256 is not UNSET:
            field_dict["expected_sha256"] = expected_sha256
        if subdomain is not UNSET:
            field_dict["subdomain"] = subdomain

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        version = d.pop("version")

        expected_sha256 = d.pop("expected_sha256", UNSET)

        subdomain = d.pop("subdomain", UNSET)

        restore_site_file_version_body = cls(
            path=path,
            version=version,
            expected_sha256=expected_sha256,
            subdomain=subdomain,
        )

        return restore_site_file_version_body
