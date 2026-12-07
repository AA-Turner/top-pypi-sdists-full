from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="StartSiteDatabaseImportBody")


@_attrs_define
class StartSiteDatabaseImportBody:
    """
    Attributes:
        size (int): The file's size in bytes.
        file_name (str | Unset):
    """

    size: int
    file_name: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        size = self.size

        file_name = self.file_name

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "size": size,
            }
        )
        if file_name is not UNSET:
            field_dict["file_name"] = file_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        size = d.pop("size")

        file_name = d.pop("file_name", UNSET)

        start_site_database_import_body = cls(
            size=size,
            file_name=file_name,
        )

        return start_site_database_import_body
