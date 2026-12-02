from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.account_import_check_quota_item import AccountImportCheckQuotaItem
    from ..models.account_import_checked_site import AccountImportCheckedSite


T = TypeVar("T", bound="AccountImportCheck")


@_attrs_define
class AccountImportCheck:
    """
    Attributes:
        sites (list[AccountImportCheckedSite]):
        valid (int):
        quota (list[AccountImportCheckQuotaItem]): Per product line - the plan's remaining room and whether it is
            enough.
    """

    sites: list[AccountImportCheckedSite]
    valid: int
    quota: list[AccountImportCheckQuotaItem]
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

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sites": sites,
                "valid": valid,
                "quota": quota,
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

        account_import_check = cls(
            sites=sites,
            valid=valid,
            quota=quota,
        )

        account_import_check.additional_properties = d
        return account_import_check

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
