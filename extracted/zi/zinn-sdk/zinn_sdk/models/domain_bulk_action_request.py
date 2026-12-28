from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_bulk_action_request_action import DomainBulkActionRequestAction
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.dns_record_match import DnsRecordMatch
    from ..models.dns_record_write import DnsRecordWrite
    from ..models.domain_bulk_action_request_mailbox import DomainBulkActionRequestMailbox
    from ..models.domain_contact import DomainContact
    from ..models.mail_forwarder_create import MailForwarderCreate


T = TypeVar("T", bound="DomainBulkActionRequest")


@_attrs_define
class DomainBulkActionRequest:
    """One bulk domain action over an explicit selection.

    Attributes:
        action (DomainBulkActionRequestAction):
        domain_ids (list[UUID]): Each domain once. At most 500 for a preview, 25 for an apply.
        nameservers (list[str] | Unset): Required for `nameservers`.
        force (bool | Unset): For `nameservers`, the override for the empty-apex refusal (see `setNameservers`).
        confirm_mail_loss (bool | Unset): Change the nameservers although mail records (MX, SPF, DMARC) of the domain
            are missing or could not be read there (otherwise refused with a 409 `refusal.dns.nameserversLoseMail` or
            `refusal.dns.nameserversMailUnchecked`). Send it only after the owner of the domain agreed. `force` never
            implies it. Optional; false when omitted.
        contact (DomainContact | Unset): An ICANN registrant contact. Every field is required on write — a registrant
            change is one record, not a set of independently patchable fields.
        record (DnsRecordMatch | DnsRecordWrite | Unset): Required for `dns_record_add` and `dns_record_delete`. For an
            add, a `DnsRecordWrite` added to every selected zone through the same guards as `createDnsRecord` (a zone that
            already holds it answers `no_change`). For a delete, a `DnsRecordMatch`: every record of that type at that name
            (and that value, when given) is deleted through the same guards as `deleteDnsRecord`; a zone with none answers
            `no_change`, and a zone that cannot be read answers `refused`.
        forwarder (MailForwarderCreate | Unset):
        mailbox (DomainBulkActionRequestMailbox | Unset): Required for `mail_mailbox_add`, the mailbox added on every
            selected domain: `local` plus optional `send` / `receive` as in `MailboxCreate`. A `password` is refused with a
            422: each domain's mailbox gets its own made password, shown once in that domain's result row.
    """

    action: DomainBulkActionRequestAction
    domain_ids: list[UUID]
    nameservers: list[str] | Unset = UNSET
    force: bool | Unset = UNSET
    confirm_mail_loss: bool | Unset = UNSET
    contact: DomainContact | Unset = UNSET
    record: DnsRecordMatch | DnsRecordWrite | Unset = UNSET
    forwarder: MailForwarderCreate | Unset = UNSET
    mailbox: DomainBulkActionRequestMailbox | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.dns_record_write import DnsRecordWrite  # noqa: PLC0415

        action = self.action.value

        domain_ids = []
        for domain_ids_item_data in self.domain_ids:
            domain_ids_item = str(domain_ids_item_data)
            domain_ids.append(domain_ids_item)

        nameservers: list[str] | Unset = UNSET
        if not isinstance(self.nameservers, Unset):
            nameservers = self.nameservers

        force = self.force

        confirm_mail_loss = self.confirm_mail_loss

        contact: dict[str, Any] | Unset = UNSET
        if not isinstance(self.contact, Unset):
            contact = self.contact.to_dict()

        record: dict[str, Any] | Unset
        if isinstance(self.record, Unset):
            record = UNSET
        elif isinstance(self.record, DnsRecordWrite):
            record = self.record.to_dict()
        else:
            record = self.record.to_dict()

        forwarder: dict[str, Any] | Unset = UNSET
        if not isinstance(self.forwarder, Unset):
            forwarder = self.forwarder.to_dict()

        mailbox: dict[str, Any] | Unset = UNSET
        if not isinstance(self.mailbox, Unset):
            mailbox = self.mailbox.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "domain_ids": domain_ids,
            }
        )
        if nameservers is not UNSET:
            field_dict["nameservers"] = nameservers
        if force is not UNSET:
            field_dict["force"] = force
        if confirm_mail_loss is not UNSET:
            field_dict["confirm_mail_loss"] = confirm_mail_loss
        if contact is not UNSET:
            field_dict["contact"] = contact
        if record is not UNSET:
            field_dict["record"] = record
        if forwarder is not UNSET:
            field_dict["forwarder"] = forwarder
        if mailbox is not UNSET:
            field_dict["mailbox"] = mailbox

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dns_record_match import DnsRecordMatch  # noqa: PLC0415
        from ..models.dns_record_write import DnsRecordWrite  # noqa: PLC0415
        from ..models.domain_bulk_action_request_mailbox import DomainBulkActionRequestMailbox  # noqa: PLC0415
        from ..models.domain_contact import DomainContact  # noqa: PLC0415
        from ..models.mail_forwarder_create import MailForwarderCreate  # noqa: PLC0415

        d = dict(src_dict)
        action = DomainBulkActionRequestAction(d.pop("action"))

        domain_ids = []
        _domain_ids = d.pop("domain_ids")
        for domain_ids_item_data in _domain_ids:
            domain_ids_item = UUID(domain_ids_item_data)

            domain_ids.append(domain_ids_item)

        nameservers = cast(list[str], d.pop("nameservers", UNSET))

        force = d.pop("force", UNSET)

        confirm_mail_loss = d.pop("confirm_mail_loss", UNSET)

        _contact = d.pop("contact", UNSET)
        contact: DomainContact | Unset
        if isinstance(_contact, Unset):
            contact = UNSET
        else:
            contact = DomainContact.from_dict(_contact)

        def _parse_record(data: object) -> DnsRecordMatch | DnsRecordWrite | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                record_type_0 = DnsRecordWrite.from_dict(data)

                return record_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            record_type_1 = DnsRecordMatch.from_dict(data)

            return record_type_1

        record = _parse_record(d.pop("record", UNSET))

        _forwarder = d.pop("forwarder", UNSET)
        forwarder: MailForwarderCreate | Unset
        if isinstance(_forwarder, Unset):
            forwarder = UNSET
        else:
            forwarder = MailForwarderCreate.from_dict(_forwarder)

        _mailbox = d.pop("mailbox", UNSET)
        mailbox: DomainBulkActionRequestMailbox | Unset
        if isinstance(_mailbox, Unset):
            mailbox = UNSET
        else:
            mailbox = DomainBulkActionRequestMailbox.from_dict(_mailbox)

        domain_bulk_action_request = cls(
            action=action,
            domain_ids=domain_ids,
            nameservers=nameservers,
            force=force,
            confirm_mail_loss=confirm_mail_loss,
            contact=contact,
            record=record,
            forwarder=forwarder,
            mailbox=mailbox,
        )

        domain_bulk_action_request.additional_properties = d
        return domain_bulk_action_request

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
