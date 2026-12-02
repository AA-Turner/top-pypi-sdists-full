from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerSiteMoveChecks")


@_attrs_define
class PartnerSiteMoveChecks:
    """What we measured on the preview after the import.

    Attributes:
        http_status (int):
        title (str):
        bytes_ (int):
        database_imported (bool):
    """

    http_status: int
    title: str
    bytes_: int
    database_imported: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        http_status = self.http_status

        title = self.title

        bytes_ = self.bytes_

        database_imported = self.database_imported

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "http_status": http_status,
                "title": title,
                "bytes": bytes_,
                "database_imported": database_imported,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        http_status = d.pop("http_status")

        title = d.pop("title")

        bytes_ = d.pop("bytes")

        database_imported = d.pop("database_imported")

        partner_site_move_checks = cls(
            http_status=http_status,
            title=title,
            bytes_=bytes_,
            database_imported=database_imported,
        )

        partner_site_move_checks.additional_properties = d
        return partner_site_move_checks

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
