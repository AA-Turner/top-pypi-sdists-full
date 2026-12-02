from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.account_import_check_quota_item import AccountImportCheckQuotaItem
    from ..models.account_import_checked_site import AccountImportCheckedSite


T = TypeVar("T", bound="AccountImportStarted")


@_attrs_define
class AccountImportStarted:
    """
    Attributes:
        sites (list[AccountImportCheckedSite]):
        valid (int):
        quota (list[AccountImportCheckQuotaItem]): Per product line - the plan's remaining room and whether it is
            enough.
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (str):
    """

    sites: list[AccountImportCheckedSite]
    valid: int
    quota: list[AccountImportCheckQuotaItem]
    id: UUID
    status: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        valid = self.valid

        quota = []
        for quota_item_data in self.quota:
            quota_item = quota_item_data.to_dict()
            quota.append(quota_item)

        id = str(self.id)

        status = self.status

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sites": sites,
                "valid": valid,
                "quota": quota,
                "id": id,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.account_import_check_quota_item import AccountImportCheckQuotaItem  # noqa: PLC0415
        from ..models.account_import_checked_site import AccountImportCheckedSite  # noqa: PLC0415

        d = dict(src_dict)
        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = AccountImportCheckedSite.from_dict(sites_item_data)

            sites.append(sites_item)

        valid = d.pop("valid")

        quota = []
        _quota = d.pop("quota")
        for quota_item_data in _quota:
            quota_item = AccountImportCheckQuotaItem.from_dict(quota_item_data)

            quota.append(quota_item)

        id = UUID(d.pop("id"))

        status = d.pop("status")

        account_import_started = cls(
            sites=sites,
            valid=valid,
            quota=quota,
            id=id,
            status=status,
        )

        account_import_started.additional_properties = d
        return account_import_started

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
