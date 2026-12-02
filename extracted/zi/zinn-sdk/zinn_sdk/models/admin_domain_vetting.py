from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_domain_vet_report import AdminDomainVetReport
    from ..models.admin_domain_vetting_top_orgs_item import AdminDomainVettingTopOrgsItem
    from ..models.admin_domain_vetting_windows_item import AdminDomainVettingWindowsItem


T = TypeVar("T", bound="AdminDomainVetting")


@_attrs_define
class AdminDomainVetting:
    """
    Attributes:
        windows (list[AdminDomainVettingWindowsItem]):
        top_orgs (list[AdminDomainVettingTopOrgsItem]):
        recent (list[AdminDomainVetReport]):
    """

    windows: list[AdminDomainVettingWindowsItem]
    top_orgs: list[AdminDomainVettingTopOrgsItem]
    recent: list[AdminDomainVetReport]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        windows = []
        for windows_item_data in self.windows:
            windows_item = windows_item_data.to_dict()
            windows.append(windows_item)

        top_orgs = []
        for top_orgs_item_data in self.top_orgs:
            top_orgs_item = top_orgs_item_data.to_dict()
            top_orgs.append(top_orgs_item)

        recent = []
        for recent_item_data in self.recent:
            recent_item = recent_item_data.to_dict()
            recent.append(recent_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "windows": windows,
                "top_orgs": top_orgs,
                "recent": recent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_domain_vet_report import AdminDomainVetReport  # noqa: PLC0415
        from ..models.admin_domain_vetting_top_orgs_item import AdminDomainVettingTopOrgsItem  # noqa: PLC0415
        from ..models.admin_domain_vetting_windows_item import AdminDomainVettingWindowsItem  # noqa: PLC0415

        d = dict(src_dict)
        windows = []
        _windows = d.pop("windows")
        for windows_item_data in _windows:
            windows_item = AdminDomainVettingWindowsItem.from_dict(windows_item_data)

            windows.append(windows_item)

        top_orgs = []
        _top_orgs = d.pop("top_orgs")
        for top_orgs_item_data in _top_orgs:
            top_orgs_item = AdminDomainVettingTopOrgsItem.from_dict(top_orgs_item_data)

            top_orgs.append(top_orgs_item)

        recent = []
        _recent = d.pop("recent")
        for recent_item_data in _recent:
            recent_item = AdminDomainVetReport.from_dict(recent_item_data)

            recent.append(recent_item)

        admin_domain_vetting = cls(
            windows=windows,
            top_orgs=top_orgs,
            recent=recent,
        )

        admin_domain_vetting.additional_properties = d
        return admin_domain_vetting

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
