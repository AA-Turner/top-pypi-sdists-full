from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerMailServiceType1")


@_attrs_define
class ContainerMailServiceType1:
    """
    Attributes:
        id (UUID):
        fqdn (str):
        status (str):
        dns_published (bool):
        mailbox_limit (int): Mailboxes this domain may hold now, bought packs included (`-1` = no limit).
        mailboxes_used (int | Unset): Mailboxes that count towards the limit.
        mailbox_quota_mb (int | Unset): Size of a new mailbox here (`0` = no limit).
    """

    id: UUID
    fqdn: str
    status: str
    dns_published: bool
    mailbox_limit: int
    mailboxes_used: int | Unset = UNSET
    mailbox_quota_mb: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        fqdn = self.fqdn

        status = self.status

        dns_published = self.dns_published

        mailbox_limit = self.mailbox_limit

        mailboxes_used = self.mailboxes_used

        mailbox_quota_mb = self.mailbox_quota_mb

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "fqdn": fqdn,
                "status": status,
                "dns_published": dns_published,
                "mailbox_limit": mailbox_limit,
            }
        )
        if mailboxes_used is not UNSET:
            field_dict["mailboxes_used"] = mailboxes_used
        if mailbox_quota_mb is not UNSET:
            field_dict["mailbox_quota_mb"] = mailbox_quota_mb

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        fqdn = d.pop("fqdn")

        status = d.pop("status")

        dns_published = d.pop("dns_published")

        mailbox_limit = d.pop("mailbox_limit")

        mailboxes_used = d.pop("mailboxes_used", UNSET)

        mailbox_quota_mb = d.pop("mailbox_quota_mb", UNSET)

        container_mail_service_type_1 = cls(
            id=id,
            fqdn=fqdn,
            status=status,
            dns_published=dns_published,
            mailbox_limit=mailbox_limit,
            mailboxes_used=mailboxes_used,
            mailbox_quota_mb=mailbox_quota_mb,
        )

        container_mail_service_type_1.additional_properties = d
        return container_mail_service_type_1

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
