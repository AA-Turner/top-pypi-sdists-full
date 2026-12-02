from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteProtectedDirectory")


@_attrs_define
class SiteProtectedDirectory:
    """One password-protected folder on a site. ⛔ It carries **no password and no way to obtain one** — see
    `SiteProtectedDirectoryCreated`.

        Attributes:
            directory (str): The folder, relative to the document root. Example: /staging.
            username (str): The name a visitor types to get in. Example: preview.
    """

    directory: str
    username: str

    def to_dict(self) -> dict[str, Any]:
        directory = self.directory

        username = self.username

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "directory": directory,
                "username": username,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        directory = d.pop("directory")

        username = d.pop("username")

        site_protected_directory = cls(
            directory=directory,
            username=username,
        )

        return site_protected_directory
