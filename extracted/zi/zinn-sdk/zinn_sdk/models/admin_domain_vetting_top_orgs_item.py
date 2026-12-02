from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminDomainVettingTopOrgsItem")


@_attrs_define
class AdminDomainVettingTopOrgsItem:
    """
    Attributes:
        org_id (UUID):
        org_name (str): The organisation's name; empty when the org no longer exists.
        reports (int):
        cost_usd (str):
    """

    org_id: UUID
    org_name: str
    reports: int
    cost_usd: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        org_name = self.org_name

        reports = self.reports

        cost_usd = self.cost_usd

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "org_name": org_name,
                "reports": reports,
                "cost_usd": cost_usd,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        reports = d.pop("reports")

        cost_usd = d.pop("cost_usd")

        admin_domain_vetting_top_orgs_item = cls(
            org_id=org_id,
            org_name=org_name,
            reports=reports,
            cost_usd=cost_usd,
        )

        admin_domain_vetting_top_orgs_item.additional_properties = d
        return admin_domain_vetting_top_orgs_item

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
