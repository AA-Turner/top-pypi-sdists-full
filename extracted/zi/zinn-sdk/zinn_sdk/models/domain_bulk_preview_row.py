from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_bulk_preview_row_mail import DomainBulkPreviewRowMail
from ..models.domain_bulk_preview_row_outcome import DomainBulkPreviewRowOutcome
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.domain_bulk_preview_row_refusal import DomainBulkPreviewRowRefusal


T = TypeVar("T", bound="DomainBulkPreviewRow")


@_attrs_define
class DomainBulkPreviewRow:
    """
    Attributes:
        domain_id (UUID):
        fqdn (str):
        outcome (DomainBulkPreviewRowOutcome):
        via (str | Unset): For a connected domain held in a linked registrar account: the vendor key (`godaddy`,
            `namecheap` …), or `connected_unknown` when an account is linked but has not listed this domain yet.
        current (Any | Unset): The mirrored value now (a boolean, or the nameserver list); null for a contact.
        target (Any | Unset): The value the action sets; null for a contact.
        status (str | Unset): For `cannot`: the domain's status.
        ownership_mode (str | Unset): For `elsewhere` / `unsupported`.
        message (str | Unset): For `cannot`: the refusal, in English.
        code (str | Unset):
        mail (DomainBulkPreviewRowMail | Unset): For `mail_records`, `none` on a `cannot` row - the domain has no email
            with us.
        refusal (DomainBulkPreviewRowRefusal | Unset):
    """

    domain_id: UUID
    fqdn: str
    outcome: DomainBulkPreviewRowOutcome
    via: str | Unset = UNSET
    current: Any | Unset = UNSET
    target: Any | Unset = UNSET
    status: str | Unset = UNSET
    ownership_mode: str | Unset = UNSET
    message: str | Unset = UNSET
    code: str | Unset = UNSET
    mail: DomainBulkPreviewRowMail | Unset = UNSET
    refusal: DomainBulkPreviewRowRefusal | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id = str(self.domain_id)

        fqdn = self.fqdn

        outcome = self.outcome.value

        via = self.via

        current = self.current

        target = self.target

        status = self.status

        ownership_mode = self.ownership_mode

        message = self.message

        code = self.code

        mail: str | Unset = UNSET
        if not isinstance(self.mail, Unset):
            mail = self.mail.value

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
        if current is not UNSET:
            field_dict["current"] = current
        if target is not UNSET:
            field_dict["target"] = target
        if status is not UNSET:
            field_dict["status"] = status
        if ownership_mode is not UNSET:
            field_dict["ownership_mode"] = ownership_mode
        if message is not UNSET:
            field_dict["message"] = message
        if code is not UNSET:
            field_dict["code"] = code
        if mail is not UNSET:
            field_dict["mail"] = mail
        if refusal is not UNSET:
            field_dict["refusal"] = refusal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_bulk_preview_row_refusal import DomainBulkPreviewRowRefusal  # noqa: PLC0415

        d = dict(src_dict)
        domain_id = UUID(d.pop("domain_id"))

        fqdn = d.pop("fqdn")

        outcome = DomainBulkPreviewRowOutcome(d.pop("outcome"))

        via = d.pop("via", UNSET)

        current = d.pop("current", UNSET)

        target = d.pop("target", UNSET)

        status = d.pop("status", UNSET)

        ownership_mode = d.pop("ownership_mode", UNSET)

        message = d.pop("message", UNSET)

        code = d.pop("code", UNSET)

        _mail = d.pop("mail", UNSET)
        mail: DomainBulkPreviewRowMail | Unset
        if isinstance(_mail, Unset):
            mail = UNSET
        else:
            mail = DomainBulkPreviewRowMail(_mail)

        _refusal = d.pop("refusal", UNSET)
        refusal: DomainBulkPreviewRowRefusal | Unset
        if isinstance(_refusal, Unset):
            refusal = UNSET
        else:
            refusal = DomainBulkPreviewRowRefusal.from_dict(_refusal)

        domain_bulk_preview_row = cls(
            domain_id=domain_id,
            fqdn=fqdn,
            outcome=outcome,
            via=via,
            current=current,
            target=target,
            status=status,
            ownership_mode=ownership_mode,
            message=message,
            code=code,
            mail=mail,
            refusal=refusal,
        )

        domain_bulk_preview_row.additional_properties = d
        return domain_bulk_preview_row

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
