from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="UnprotectSiteDirectoryBody")


@_attrs_define
class UnprotectSiteDirectoryBody:
    """
    Attributes:
        directory (str): The folder, exactly as `SiteProtection.directories` reports it. Normalised the same way on both
            sides, so the folder that is unprotected is the one that was named. Example: /staging.
    """

    directory: str

    def to_dict(self) -> dict[str, Any]:
        directory = self.directory

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "directory": directory,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        directory = d.pop("directory")

        unprotect_site_directory_body = cls(
            directory=directory,
        )

        return unprotect_site_directory_body
