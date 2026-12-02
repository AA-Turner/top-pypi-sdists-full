from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.holder_verification_open_holder_kind import HolderVerificationOpenHolderKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="HolderVerificationOpen")


@_attrs_define
class HolderVerificationOpen:
    """Name the domain by `domain_id` or `fqdn`.

    Attributes:
        domain_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        fqdn (str | Unset):
        holder_kind (HolderVerificationOpenHolderKind | Unset):
        issued_at (datetime.datetime | Unset):
        deadline_at (datetime.datetime | Unset):
        registry_reference (str | Unset):
        note (str | Unset):
        confirmed (bool | Unset):  Default: True.
    """

    domain_id: UUID | Unset = UNSET
    fqdn: str | Unset = UNSET
    holder_kind: HolderVerificationOpenHolderKind | Unset = UNSET
    issued_at: datetime.datetime | Unset = UNSET
    deadline_at: datetime.datetime | Unset = UNSET
    registry_reference: str | Unset = UNSET
    note: str | Unset = UNSET
    confirmed: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id: str | Unset = UNSET
        if not isinstance(self.domain_id, Unset):
            domain_id = str(self.domain_id)

        fqdn = self.fqdn

        holder_kind: str | Unset = UNSET
        if not isinstance(self.holder_kind, Unset):
            holder_kind = self.holder_kind.value

        issued_at: str | Unset = UNSET
        if not isinstance(self.issued_at, Unset):
            issued_at = self.issued_at.isoformat()

        deadline_at: str | Unset = UNSET
        if not isinstance(self.deadline_at, Unset):
            deadline_at = self.deadline_at.isoformat()

        registry_reference = self.registry_reference

        note = self.note

        confirmed = self.confirmed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if domain_id is not UNSET:
            field_dict["domain_id"] = domain_id
        if fqdn is not UNSET:
            field_dict["fqdn"] = fqdn
        if holder_kind is not UNSET:
            field_dict["holder_kind"] = holder_kind
        if issued_at is not UNSET:
            field_dict["issued_at"] = issued_at
        if deadline_at is not UNSET:
            field_dict["deadline_at"] = deadline_at
        if registry_reference is not UNSET:
            field_dict["registry_reference"] = registry_reference
        if note is not UNSET:
            field_dict["note"] = note
        if confirmed is not UNSET:
            field_dict["confirmed"] = confirmed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _domain_id = d.pop("domain_id", UNSET)
        domain_id: UUID | Unset
        if isinstance(_domain_id, Unset):
            domain_id = UNSET
        else:
            domain_id = UUID(_domain_id)

        fqdn = d.pop("fqdn", UNSET)

        _holder_kind = d.pop("holder_kind", UNSET)
        holder_kind: HolderVerificationOpenHolderKind | Unset
        if isinstance(_holder_kind, Unset):
            holder_kind = UNSET
        else:
            holder_kind = HolderVerificationOpenHolderKind(_holder_kind)

        _issued_at = d.pop("issued_at", UNSET)
        issued_at: datetime.datetime | Unset
        if isinstance(_issued_at, Unset):
            issued_at = UNSET
        else:
            issued_at = datetime.datetime.fromisoformat(_issued_at)

        _deadline_at = d.pop("deadline_at", UNSET)
        deadline_at: datetime.datetime | Unset
        if isinstance(_deadline_at, Unset):
            deadline_at = UNSET
        else:
            deadline_at = datetime.datetime.fromisoformat(_deadline_at)

        registry_reference = d.pop("registry_reference", UNSET)

        note = d.pop("note", UNSET)

        confirmed = d.pop("confirmed", UNSET)

        holder_verification_open = cls(
            domain_id=domain_id,
            fqdn=fqdn,
            holder_kind=holder_kind,
            issued_at=issued_at,
            deadline_at=deadline_at,
            registry_reference=registry_reference,
            note=note,
            confirmed=confirmed,
        )

        holder_verification_open.additional_properties = d
        return holder_verification_open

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
