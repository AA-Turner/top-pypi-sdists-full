from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_report_client_totals_item import AdsReportClientTotalsItem


T = TypeVar("T", bound="AdsReportClient")


@_attrs_define
class AdsReportClient:
    """
    Attributes:
        org_id (UUID):
        name (str):
        accounts (int):
        changes_applied (int):
        fraud_exclusions (int):
        totals (list[AdsReportClientTotalsItem]):
    """

    org_id: UUID
    name: str
    accounts: int
    changes_applied: int
    fraud_exclusions: int
    totals: list[AdsReportClientTotalsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        name = self.name

        accounts = self.accounts

        changes_applied = self.changes_applied

        fraud_exclusions = self.fraud_exclusions

        totals = []
        for totals_item_data in self.totals:
            totals_item = totals_item_data.to_dict()
            totals.append(totals_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "name": name,
                "accounts": accounts,
                "changes_applied": changes_applied,
                "fraud_exclusions": fraud_exclusions,
                "totals": totals,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_report_client_totals_item import AdsReportClientTotalsItem  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        accounts = d.pop("accounts")

        changes_applied = d.pop("changes_applied")

        fraud_exclusions = d.pop("fraud_exclusions")

        totals = []
        _totals = d.pop("totals")
        for totals_item_data in _totals:
            totals_item = AdsReportClientTotalsItem.from_dict(totals_item_data)

            totals.append(totals_item)

        ads_report_client = cls(
            org_id=org_id,
            name=name,
            accounts=accounts,
            changes_applied=changes_applied,
            fraud_exclusions=fraud_exclusions,
            totals=totals,
        )

        ads_report_client.additional_properties = d
        return ads_report_client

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
