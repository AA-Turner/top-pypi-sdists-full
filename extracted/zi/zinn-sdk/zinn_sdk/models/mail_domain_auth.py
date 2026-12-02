from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MailDomainAuth")


@_attrs_define
class MailDomainAuth:
    """
    Attributes:
        fqdn (str):
        org_id (UUID):
        messages_reported_7d (int):
        dmarc_failed_7d (int):
        foreign_authenticated_7d (int): Of the DMARC-failing messages, those sent by a server that is not ours but that
            authenticated as itself (SPF or DKIM passed, unaligned): usually a service the customer uses and never aligned.
            Shown to staff only; it never feeds the DMARC-failing alert.
    """

    fqdn: str
    org_id: UUID
    messages_reported_7d: int
    dmarc_failed_7d: int
    foreign_authenticated_7d: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        org_id = str(self.org_id)

        messages_reported_7d = self.messages_reported_7d

        dmarc_failed_7d = self.dmarc_failed_7d

        foreign_authenticated_7d = self.foreign_authenticated_7d

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "org_id": org_id,
                "messages_reported_7d": messages_reported_7d,
                "dmarc_failed_7d": dmarc_failed_7d,
                "foreign_authenticated_7d": foreign_authenticated_7d,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        org_id = UUID(d.pop("org_id"))

        messages_reported_7d = d.pop("messages_reported_7d")

        dmarc_failed_7d = d.pop("dmarc_failed_7d")

        foreign_authenticated_7d = d.pop("foreign_authenticated_7d")

        mail_domain_auth = cls(
            fqdn=fqdn,
            org_id=org_id,
            messages_reported_7d=messages_reported_7d,
            dmarc_failed_7d=dmarc_failed_7d,
            foreign_authenticated_7d=foreign_authenticated_7d,
        )

        mail_domain_auth.additional_properties = d
        return mail_domain_auth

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
