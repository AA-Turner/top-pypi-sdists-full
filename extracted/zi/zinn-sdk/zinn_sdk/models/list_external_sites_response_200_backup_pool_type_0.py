from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ListExternalSitesResponse200BackupPoolType0")


@_attrs_define
class ListExternalSitesResponse200BackupPoolType0:
    """The account's agency backup pool (ANS-228), or null when it holds none or the request spans more than one
    organisation. `sites` and `pool_bytes` are what the paid bundle and its extras grant; `sites_used` counts the
    connected external sites inside the pool and `used_bytes` sums their last stored backup.

        Attributes:
            sites (int):
            sites_used (int):
            pool_bytes (int):
            used_bytes (int):
    """

    sites: int
    sites_used: int
    pool_bytes: int
    used_bytes: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sites = self.sites

        sites_used = self.sites_used

        pool_bytes = self.pool_bytes

        used_bytes = self.used_bytes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sites": sites,
                "sites_used": sites_used,
                "pool_bytes": pool_bytes,
                "used_bytes": used_bytes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sites = d.pop("sites")

        sites_used = d.pop("sites_used")

        pool_bytes = d.pop("pool_bytes")

        used_bytes = d.pop("used_bytes")

        list_external_sites_response_200_backup_pool_type_0 = cls(
            sites=sites,
            sites_used=sites_used,
            pool_bytes=pool_bytes,
            used_bytes=used_bytes,
        )

        list_external_sites_response_200_backup_pool_type_0.additional_properties = d
        return list_external_sites_response_200_backup_pool_type_0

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
