from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.reseller_overview_mail_dns_records_item import ResellerOverviewMailDnsRecordsItem


T = TypeVar("T", bound="ResellerOverviewMail")


@_attrs_define
class ResellerOverviewMail:
    """
    Attributes:
        sending_domain (str):
        verified (bool):
        in_use (str): Empty until verified — an unverified domain does not deliver, so "typed" must never read as "in
            use".
        status (str):
        dns_records (list[ResellerOverviewMailDnsRecordsItem]):
        manage_route (str):
    """

    sending_domain: str
    verified: bool
    in_use: str
    status: str
    dns_records: list[ResellerOverviewMailDnsRecordsItem]
    manage_route: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sending_domain = self.sending_domain

        verified = self.verified

        in_use = self.in_use

        status = self.status

        dns_records = []
        for dns_records_item_data in self.dns_records:
            dns_records_item = dns_records_item_data.to_dict()
            dns_records.append(dns_records_item)

        manage_route = self.manage_route

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sending_domain": sending_domain,
                "verified": verified,
                "in_use": in_use,
                "status": status,
                "dns_records": dns_records,
                "manage_route": manage_route,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_overview_mail_dns_records_item import ResellerOverviewMailDnsRecordsItem  # noqa: PLC0415

        d = dict(src_dict)
        sending_domain = d.pop("sending_domain")

        verified = d.pop("verified")

        in_use = d.pop("in_use")

        status = d.pop("status")

        dns_records = []
        _dns_records = d.pop("dns_records")
        for dns_records_item_data in _dns_records:
            dns_records_item = ResellerOverviewMailDnsRecordsItem.from_dict(dns_records_item_data)

            dns_records.append(dns_records_item)

        manage_route = d.pop("manage_route")

        reseller_overview_mail = cls(
            sending_domain=sending_domain,
            verified=verified,
            in_use=in_use,
            status=status,
            dns_records=dns_records,
            manage_route=manage_route,
        )

        reseller_overview_mail.additional_properties = d
        return reseller_overview_mail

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
