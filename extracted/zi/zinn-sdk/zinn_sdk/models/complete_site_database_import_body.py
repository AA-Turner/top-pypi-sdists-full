from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="CompleteSiteDatabaseImportBody")


@_attrs_define
class CompleteSiteDatabaseImportBody:
    """
    Attributes:
        sha256 (str):
        confirm (str): The database's name, typed by the customer.
    """

    sha256: str
    confirm: str

    def to_dict(self) -> dict[str, Any]:
        sha256 = self.sha256

        confirm = self.confirm

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "sha256": sha256,
                "confirm": confirm,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sha256 = d.pop("sha256")

        confirm = d.pop("confirm")

        complete_site_database_import_body = cls(
            sha256=sha256,
            confirm=confirm,
        )

        return complete_site_database_import_body
