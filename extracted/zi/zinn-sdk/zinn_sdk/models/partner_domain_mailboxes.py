from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_domain_mailboxes_mail_status import PartnerDomainMailboxesMailStatus

if TYPE_CHECKING:
    from ..models.partner_domain_mailboxes_mailboxes_item import PartnerDomainMailboxesMailboxesItem


T = TypeVar("T", bound="PartnerDomainMailboxes")


@_attrs_define
class PartnerDomainMailboxes:
    """
    Attributes:
        fqdn (str):
        mail_status (PartnerDomainMailboxesMailStatus): `pending_domain` until the domain's mail service exists
            (registration not done yet), then `provisioning`, then `active`.
        mailboxes (list[PartnerDomainMailboxesMailboxesItem]):
    """

    fqdn: str
    mail_status: PartnerDomainMailboxesMailStatus
    mailboxes: list[PartnerDomainMailboxesMailboxesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        mail_status = self.mail_status.value

        mailboxes = []
        for mailboxes_item_data in self.mailboxes:
            mailboxes_item = mailboxes_item_data.to_dict()
            mailboxes.append(mailboxes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "mail_status": mail_status,
                "mailboxes": mailboxes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_domain_mailboxes_mailboxes_item import PartnerDomainMailboxesMailboxesItem  # noqa: PLC0415

        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        mail_status = PartnerDomainMailboxesMailStatus(d.pop("mail_status"))

        mailboxes = []
        _mailboxes = d.pop("mailboxes")
        for mailboxes_item_data in _mailboxes:
            mailboxes_item = PartnerDomainMailboxesMailboxesItem.from_dict(mailboxes_item_data)

            mailboxes.append(mailboxes_item)

        partner_domain_mailboxes = cls(
            fqdn=fqdn,
            mail_status=mail_status,
            mailboxes=mailboxes,
        )

        partner_domain_mailboxes.additional_properties = d
        return partner_domain_mailboxes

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
