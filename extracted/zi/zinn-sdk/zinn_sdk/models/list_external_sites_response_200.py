from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.external_site import ExternalSite
    from ..models.list_external_sites_response_200_backup_pool_type_0 import ListExternalSitesResponse200BackupPoolType0


T = TypeVar("T", bound="ListExternalSitesResponse200")


@_attrs_define
class ListExternalSitesResponse200:
    """
    Attributes:
        items (list[ExternalSite]):
        total (int):
        backup_pool (ListExternalSitesResponse200BackupPoolType0 | None | Unset): The account's agency backup pool
            (ANS-228), or null when it holds none or the request spans more than one organisation. `sites` and `pool_bytes`
            are what the paid bundle and its extras grant; `sites_used` counts the connected external sites inside the pool
            and `used_bytes` sums their last stored backup.
    """

    items: list[ExternalSite]
    total: int
    backup_pool: ListExternalSitesResponse200BackupPoolType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.list_external_sites_response_200_backup_pool_type_0 import (
            ListExternalSitesResponse200BackupPoolType0,  # noqa: PLC0415
        )

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        total = self.total

        backup_pool: dict[str, Any] | None | Unset
        if isinstance(self.backup_pool, Unset):
            backup_pool = UNSET
        elif isinstance(self.backup_pool, ListExternalSitesResponse200BackupPoolType0):
            backup_pool = self.backup_pool.to_dict()
        else:
            backup_pool = self.backup_pool

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "total": total,
            }
        )
        if backup_pool is not UNSET:
            field_dict["backup_pool"] = backup_pool

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.external_site import ExternalSite  # noqa: PLC0415
        from ..models.list_external_sites_response_200_backup_pool_type_0 import (
            ListExternalSitesResponse200BackupPoolType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = ExternalSite.from_dict(items_item_data)

            items.append(items_item)

        total = d.pop("total")

        def _parse_backup_pool(data: object) -> ListExternalSitesResponse200BackupPoolType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                backup_pool_type_0 = ListExternalSitesResponse200BackupPoolType0.from_dict(data)

                return backup_pool_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ListExternalSitesResponse200BackupPoolType0 | None | Unset, data)

        backup_pool = _parse_backup_pool(d.pop("backup_pool", UNSET))

        list_external_sites_response_200 = cls(
            items=items,
            total=total,
            backup_pool=backup_pool,
        )

        list_external_sites_response_200.additional_properties = d
        return list_external_sites_response_200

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
