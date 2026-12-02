from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_domain_vet_report import AdminDomainVetReport
    from ..models.admin_domain_vetting_org_ledger_item import AdminDomainVettingOrgLedgerItem


T = TypeVar("T", bound="AdminDomainVettingOrg")


@_attrs_define
class AdminDomainVettingOrg:
    """
    Attributes:
        org_id (UUID):
        credits_ (int):
        ledger (list[AdminDomainVettingOrgLedgerItem]):
        reports (list[AdminDomainVetReport]):
    """

    org_id: UUID
    credits_: int
    ledger: list[AdminDomainVettingOrgLedgerItem]
    reports: list[AdminDomainVetReport]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        credits_ = self.credits_

        ledger = []
        for ledger_item_data in self.ledger:
            ledger_item = ledger_item_data.to_dict()
            ledger.append(ledger_item)

        reports = []
        for reports_item_data in self.reports:
            reports_item = reports_item_data.to_dict()
            reports.append(reports_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "credits": credits_,
                "ledger": ledger,
                "reports": reports,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_domain_vet_report import AdminDomainVetReport  # noqa: PLC0415
        from ..models.admin_domain_vetting_org_ledger_item import AdminDomainVettingOrgLedgerItem  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        credits_ = d.pop("credits")

        ledger = []
        _ledger = d.pop("ledger")
        for ledger_item_data in _ledger:
            ledger_item = AdminDomainVettingOrgLedgerItem.from_dict(ledger_item_data)

            ledger.append(ledger_item)

        reports = []
        _reports = d.pop("reports")
        for reports_item_data in _reports:
            reports_item = AdminDomainVetReport.from_dict(reports_item_data)

            reports.append(reports_item)

        admin_domain_vetting_org = cls(
            org_id=org_id,
            credits_=credits_,
            ledger=ledger,
            reports=reports,
        )

        admin_domain_vetting_org.additional_properties = d
        return admin_domain_vetting_org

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
