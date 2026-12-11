from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.domain_bulk_action_request_action import DomainBulkActionRequestAction
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.dns_record_write import DnsRecordWrite
    from ..models.domain_contact import DomainContact


T = TypeVar("T", bound="DomainBulkActionRequest")


@_attrs_define
class DomainBulkActionRequest:
    """One bulk domain action over an explicit selection (P4-061).

    Attributes:
        action (DomainBulkActionRequestAction):
        domain_ids (list[UUID]): Each domain once. At most 500 for a preview, 25 for an apply.
        nameservers (list[str] | Unset): Required for `nameservers`.
        force (bool | Unset): For `nameservers`, the override for the empty-apex refusal (see `setNameservers`).
        contact (DomainContact | Unset): An ICANN registrant contact. Every field is required on write — a registrant
            change is one record, not a set of independently patchable fields.
        record (DnsRecordWrite | Unset): Create/replace a DNS record. Priority is required for MX/SRV/SVCB/HTTPS and
            rejected otherwise. The value of a structured type (SRV, CAA, TLSA, PTR, SVCB, HTTPS) must fit its grammar (see
            `DnsRecordType`) or the write is a `422` naming the field; it is stored in the canonical spelling. A value the
            provider itself refuses is a `422` (`refusal.dns.recordRejected`).
    """

    action: DomainBulkActionRequestAction
    domain_ids: list[UUID]
    nameservers: list[str] | Unset = UNSET
    force: bool | Unset = UNSET
    contact: DomainContact | Unset = UNSET
    record: DnsRecordWrite | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        domain_ids = []
        for domain_ids_item_data in self.domain_ids:
            domain_ids_item = str(domain_ids_item_data)
            domain_ids.append(domain_ids_item)

        nameservers: list[str] | Unset = UNSET
        if not isinstance(self.nameservers, Unset):
            nameservers = self.nameservers

        force = self.force

        contact: dict[str, Any] | Unset = UNSET
        if not isinstance(self.contact, Unset):
            contact = self.contact.to_dict()

        record: dict[str, Any] | Unset = UNSET
        if not isinstance(self.record, Unset):
            record = self.record.to_dict()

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
        if contact is not UNSET:
            field_dict["contact"] = contact
        if record is not UNSET:
            field_dict["record"] = record

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dns_record_write import DnsRecordWrite  # noqa: PLC0415
        from ..models.domain_contact import DomainContact  # noqa: PLC0415

        d = dict(src_dict)
        action = DomainBulkActionRequestAction(d.pop("action"))

        domain_ids = []
        _domain_ids = d.pop("domain_ids")
        for domain_ids_item_data in _domain_ids:
            domain_ids_item = UUID(domain_ids_item_data)

            domain_ids.append(domain_ids_item)

        nameservers = cast(list[str], d.pop("nameservers", UNSET))

        force = d.pop("force", UNSET)

        _contact = d.pop("contact", UNSET)
        contact: DomainContact | Unset
        if isinstance(_contact, Unset):
            contact = UNSET
        else:
            contact = DomainContact.from_dict(_contact)

        _record = d.pop("record", UNSET)
        record: DnsRecordWrite | Unset
        if isinstance(_record, Unset):
            record = UNSET
        else:
            record = DnsRecordWrite.from_dict(_record)

        domain_bulk_action_request = cls(
            action=action,
            domain_ids=domain_ids,
            nameservers=nameservers,
            force=force,
            contact=contact,
            record=record,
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
