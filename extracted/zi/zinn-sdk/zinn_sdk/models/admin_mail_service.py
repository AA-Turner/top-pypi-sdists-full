from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_mail_service_status import AdminMailServiceStatus

T = TypeVar("T", bound="AdminMailService")


@_attrs_define
class AdminMailService:
    """One of a customer's mail services, as STAFF see it. Deliberately narrower than the customer's own `MailService`: it
    carries mailbox **counts** and never mailbox addresses. A support agent needs to know whether a domain has email,
    whether it provisioned and how full it is - none of which requires the list of who has a mailbox, which is the
    customer's own correspondence metadata.

        Attributes:
            id (UUID):
            fqdn (str): The domain the mailboxes are on.
            status (AdminMailServiceStatus): The mail service's lifecycle state.
            provider (str):
            mailbox_limit (int): How many mailboxes the plan allows on this domain. Negative = uncapped.
            mailbox_quota_mb (int): The size of one mailbox
            mailboxes_used (int): How many mailboxes exist on it.
            used_mb (int): Total space used across every mailbox on this domain, in MB, as of the last quota reconcile. `0`
                when nothing has been measured yet.
            dns_applied_at (datetime.datetime | None): When this domain's mail records were published. **Null means the MX
                was never published** - mail is set up but nothing is arriving, which is precisely what a customer reports as
                "my email doesn't work".
            created_at (datetime.datetime):
    """

    id: UUID
    fqdn: str
    status: AdminMailServiceStatus
    provider: str
    mailbox_limit: int
    mailbox_quota_mb: int
    mailboxes_used: int
    used_mb: int
    dns_applied_at: datetime.datetime | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        fqdn = self.fqdn

        status = self.status.value

        provider = self.provider

        mailbox_limit = self.mailbox_limit

        mailbox_quota_mb = self.mailbox_quota_mb

        mailboxes_used = self.mailboxes_used

        used_mb = self.used_mb

        dns_applied_at: None | str
        if isinstance(self.dns_applied_at, datetime.datetime):
            dns_applied_at = self.dns_applied_at.isoformat()
        else:
            dns_applied_at = self.dns_applied_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "fqdn": fqdn,
                "status": status,
                "provider": provider,
                "mailbox_limit": mailbox_limit,
                "mailbox_quota_mb": mailbox_quota_mb,
                "mailboxes_used": mailboxes_used,
                "used_mb": used_mb,
                "dns_applied_at": dns_applied_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        fqdn = d.pop("fqdn")

        status = AdminMailServiceStatus(d.pop("status"))

        provider = d.pop("provider")

        mailbox_limit = d.pop("mailbox_limit")

        mailbox_quota_mb = d.pop("mailbox_quota_mb")

        mailboxes_used = d.pop("mailboxes_used")

        used_mb = d.pop("used_mb")

        def _parse_dns_applied_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                dns_applied_at_type_0 = datetime.datetime.fromisoformat(data)

                return dns_applied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        dns_applied_at = _parse_dns_applied_at(d.pop("dns_applied_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        admin_mail_service = cls(
            id=id,
            fqdn=fqdn,
            status=status,
            provider=provider,
            mailbox_limit=mailbox_limit,
            mailbox_quota_mb=mailbox_quota_mb,
            mailboxes_used=mailboxes_used,
            used_mb=used_mb,
            dns_applied_at=dns_applied_at,
            created_at=created_at,
        )

        admin_mail_service.additional_properties = d
        return admin_mail_service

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
