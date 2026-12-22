from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_bulk_result_mail import DomainBulkResultMail
from ..models.domain_bulk_result_outcome import DomainBulkResultOutcome
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.domain_bulk_result_refusal import DomainBulkResultRefusal


T = TypeVar("T", bound="DomainBulkResult")


@_attrs_define
class DomainBulkResult:
    """
    Attributes:
        domain_id (UUID):
        fqdn (str):
        outcome (DomainBulkResultOutcome):
        via (str | Unset): The linked registrar connection the row went through (see the preview row).
        ownership_mode (str | Unset):
        message (str | Unset):
        code (str | Unset):
        deleted (int | Unset): For `dns_record_delete`, how many records were deleted in this zone.
        mail (DomainBulkResultMail | Unset): For `mail_records`: `none` when the domain has no email with us, so there
            are no mail records to publish (`no_change`).
        mailbox_exists (bool | Unset): For `mail_mailbox_add`, true on a `no_change` row whose domain already has that
            mailbox.
        address (str | Unset): For an `applied` `mail_mailbox_add` row, the new mailbox's address.
        password (str | Unset): For an `applied` `mail_mailbox_add` row only: the password made for that mailbox.
            Returned once, in this response; it is never stored in plain text or shown again.
        refusal (DomainBulkResultRefusal | Unset):
    """

    domain_id: UUID
    fqdn: str
    outcome: DomainBulkResultOutcome
    via: str | Unset = UNSET
    ownership_mode: str | Unset = UNSET
    message: str | Unset = UNSET
    code: str | Unset = UNSET
    deleted: int | Unset = UNSET
    mail: DomainBulkResultMail | Unset = UNSET
    mailbox_exists: bool | Unset = UNSET
    address: str | Unset = UNSET
    password: str | Unset = UNSET
    refusal: DomainBulkResultRefusal | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id = str(self.domain_id)

        fqdn = self.fqdn

        outcome = self.outcome.value

        via = self.via

        ownership_mode = self.ownership_mode

        message = self.message

        code = self.code

        deleted = self.deleted

        mail: str | Unset = UNSET
        if not isinstance(self.mail, Unset):
            mail = self.mail.value

        mailbox_exists = self.mailbox_exists

        address = self.address

        password = self.password

        refusal: dict[str, Any] | Unset = UNSET
        if not isinstance(self.refusal, Unset):
            refusal = self.refusal.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain_id": domain_id,
                "fqdn": fqdn,
                "outcome": outcome,
            }
        )
        if via is not UNSET:
            field_dict["via"] = via
        if ownership_mode is not UNSET:
            field_dict["ownership_mode"] = ownership_mode
        if message is not UNSET:
            field_dict["message"] = message
        if code is not UNSET:
            field_dict["code"] = code
        if deleted is not UNSET:
            field_dict["deleted"] = deleted
        if mail is not UNSET:
            field_dict["mail"] = mail
        if mailbox_exists is not UNSET:
            field_dict["mailbox_exists"] = mailbox_exists
        if address is not UNSET:
            field_dict["address"] = address
        if password is not UNSET:
            field_dict["password"] = password
        if refusal is not UNSET:
            field_dict["refusal"] = refusal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_bulk_result_refusal import DomainBulkResultRefusal  # noqa: PLC0415

        d = dict(src_dict)
        domain_id = UUID(d.pop("domain_id"))

        fqdn = d.pop("fqdn")

        outcome = DomainBulkResultOutcome(d.pop("outcome"))

        via = d.pop("via", UNSET)

        ownership_mode = d.pop("ownership_mode", UNSET)

        message = d.pop("message", UNSET)

        code = d.pop("code", UNSET)

        deleted = d.pop("deleted", UNSET)

        _mail = d.pop("mail", UNSET)
        mail: DomainBulkResultMail | Unset
        if isinstance(_mail, Unset):
            mail = UNSET
        else:
            mail = DomainBulkResultMail(_mail)

        mailbox_exists = d.pop("mailbox_exists", UNSET)

        address = d.pop("address", UNSET)

        password = d.pop("password", UNSET)

        _refusal = d.pop("refusal", UNSET)
        refusal: DomainBulkResultRefusal | Unset
        if isinstance(_refusal, Unset):
            refusal = UNSET
        else:
            refusal = DomainBulkResultRefusal.from_dict(_refusal)

        domain_bulk_result = cls(
            domain_id=domain_id,
            fqdn=fqdn,
            outcome=outcome,
            via=via,
            ownership_mode=ownership_mode,
            message=message,
            code=code,
            deleted=deleted,
            mail=mail,
            mailbox_exists=mailbox_exists,
            address=address,
            password=password,
            refusal=refusal,
        )

        domain_bulk_result.additional_properties = d
        return domain_bulk_result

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
