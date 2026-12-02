from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.account_import_site import AccountImportSite


T = TypeVar("T", bound="AccountImport")


@_attrs_define
class AccountImport:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (str):
        source (str):
        host (str):
        created_at (datetime.datetime):
        sites (list[AccountImportSite]):
    """

    id: UUID
    status: str
    source: str
    host: str
    created_at: datetime.datetime
    sites: list[AccountImportSite]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status

        source = self.source

        host = self.host

        created_at = self.created_at.isoformat()

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "source": source,
                "host": host,
                "created_at": created_at,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.account_import_site import AccountImportSite  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = d.pop("status")

        source = d.pop("source")

        host = d.pop("host")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = AccountImportSite.from_dict(sites_item_data)

            sites.append(sites_item)

        account_import = cls(
            id=id,
            status=status,
            source=source,
            host=host,
            created_at=created_at,
            sites=sites,
        )

        account_import.additional_properties = d
        return account_import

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
