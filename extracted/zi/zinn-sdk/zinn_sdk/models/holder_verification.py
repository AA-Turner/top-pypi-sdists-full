from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.holder_document_kind import HolderDocumentKind
from ..models.holder_verification_holder_kind import HolderVerificationHolderKind
from ..models.holder_verification_status import HolderVerificationStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.holder_verification_document import HolderVerificationDocument


T = TypeVar("T", bound="HolderVerification")


@_attrs_define
class HolderVerification:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        fqdn (str):
        holder_kind (HolderVerificationHolderKind):
        status (HolderVerificationStatus): `pending_confirmation` is staff-only (a detected request not yet confirmed)
            and never returned to a customer or partner.
        issued_at (datetime.datetime | None):
        deadline_at (datetime.datetime | None):
        days_left (int): Whole days to the deadline, rounded DOWN, never below 0.
        required_documents (list[HolderDocumentKind]):
        missing_documents (list[HolderDocumentKind]):
        customer_message (str): What our verification team asked you to change; empty when nothing.
        documents (list[HolderVerificationDocument]):
        submitted_at (datetime.datetime | None | Unset):
        registrar_submitted_at (datetime.datetime | None | Unset):
        closed_at (datetime.datetime | None | Unset):
        documents_purged_at (datetime.datetime | None | Unset):
    """

    id: UUID
    domain_id: UUID
    fqdn: str
    holder_kind: HolderVerificationHolderKind
    status: HolderVerificationStatus
    issued_at: datetime.datetime | None
    deadline_at: datetime.datetime | None
    days_left: int
    required_documents: list[HolderDocumentKind]
    missing_documents: list[HolderDocumentKind]
    customer_message: str
    documents: list[HolderVerificationDocument]
    submitted_at: datetime.datetime | None | Unset = UNSET
    registrar_submitted_at: datetime.datetime | None | Unset = UNSET
    closed_at: datetime.datetime | None | Unset = UNSET
    documents_purged_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        domain_id = str(self.domain_id)

        fqdn = self.fqdn

        holder_kind = self.holder_kind.value

        status = self.status.value

        issued_at: None | str
        if isinstance(self.issued_at, datetime.datetime):
            issued_at = self.issued_at.isoformat()
        else:
            issued_at = self.issued_at

        deadline_at: None | str
        if isinstance(self.deadline_at, datetime.datetime):
            deadline_at = self.deadline_at.isoformat()
        else:
            deadline_at = self.deadline_at

        days_left = self.days_left

        required_documents = []
        for required_documents_item_data in self.required_documents:
            required_documents_item = required_documents_item_data.value
            required_documents.append(required_documents_item)

        missing_documents = []
        for missing_documents_item_data in self.missing_documents:
            missing_documents_item = missing_documents_item_data.value
            missing_documents.append(missing_documents_item)

        customer_message = self.customer_message

        documents = []
        for documents_item_data in self.documents:
            documents_item = documents_item_data.to_dict()
            documents.append(documents_item)

        submitted_at: None | str | Unset
        if isinstance(self.submitted_at, Unset):
            submitted_at = UNSET
        elif isinstance(self.submitted_at, datetime.datetime):
            submitted_at = self.submitted_at.isoformat()
        else:
            submitted_at = self.submitted_at

        registrar_submitted_at: None | str | Unset
        if isinstance(self.registrar_submitted_at, Unset):
            registrar_submitted_at = UNSET
        elif isinstance(self.registrar_submitted_at, datetime.datetime):
            registrar_submitted_at = self.registrar_submitted_at.isoformat()
        else:
            registrar_submitted_at = self.registrar_submitted_at

        closed_at: None | str | Unset
        if isinstance(self.closed_at, Unset):
            closed_at = UNSET
        elif isinstance(self.closed_at, datetime.datetime):
            closed_at = self.closed_at.isoformat()
        else:
            closed_at = self.closed_at

        documents_purged_at: None | str | Unset
        if isinstance(self.documents_purged_at, Unset):
            documents_purged_at = UNSET
        elif isinstance(self.documents_purged_at, datetime.datetime):
            documents_purged_at = self.documents_purged_at.isoformat()
        else:
            documents_purged_at = self.documents_purged_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "domain_id": domain_id,
                "fqdn": fqdn,
                "holder_kind": holder_kind,
                "status": status,
                "issued_at": issued_at,
                "deadline_at": deadline_at,
                "days_left": days_left,
                "required_documents": required_documents,
                "missing_documents": missing_documents,
                "customer_message": customer_message,
                "documents": documents,
            }
        )
        if submitted_at is not UNSET:
            field_dict["submitted_at"] = submitted_at
        if registrar_submitted_at is not UNSET:
            field_dict["registrar_submitted_at"] = registrar_submitted_at
        if closed_at is not UNSET:
            field_dict["closed_at"] = closed_at
        if documents_purged_at is not UNSET:
            field_dict["documents_purged_at"] = documents_purged_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.holder_verification_document import HolderVerificationDocument  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        domain_id = UUID(d.pop("domain_id"))

        fqdn = d.pop("fqdn")

        holder_kind = HolderVerificationHolderKind(d.pop("holder_kind"))

        status = HolderVerificationStatus(d.pop("status"))

        def _parse_issued_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                issued_at_type_0 = datetime.datetime.fromisoformat(data)

                return issued_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        issued_at = _parse_issued_at(d.pop("issued_at"))

        def _parse_deadline_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                deadline_at_type_0 = datetime.datetime.fromisoformat(data)

                return deadline_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        deadline_at = _parse_deadline_at(d.pop("deadline_at"))

        days_left = d.pop("days_left")

        required_documents = []
        _required_documents = d.pop("required_documents")
        for required_documents_item_data in _required_documents:
            required_documents_item = HolderDocumentKind(required_documents_item_data)

            required_documents.append(required_documents_item)

        missing_documents = []
        _missing_documents = d.pop("missing_documents")
        for missing_documents_item_data in _missing_documents:
            missing_documents_item = HolderDocumentKind(missing_documents_item_data)

            missing_documents.append(missing_documents_item)

        customer_message = d.pop("customer_message")

        documents = []
        _documents = d.pop("documents")
        for documents_item_data in _documents:
            documents_item = HolderVerificationDocument.from_dict(documents_item_data)

            documents.append(documents_item)

        def _parse_submitted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                submitted_at_type_0 = datetime.datetime.fromisoformat(data)

                return submitted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        submitted_at = _parse_submitted_at(d.pop("submitted_at", UNSET))

        def _parse_registrar_submitted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                registrar_submitted_at_type_0 = datetime.datetime.fromisoformat(data)

                return registrar_submitted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        registrar_submitted_at = _parse_registrar_submitted_at(d.pop("registrar_submitted_at", UNSET))

        def _parse_closed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                closed_at_type_0 = datetime.datetime.fromisoformat(data)

                return closed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        closed_at = _parse_closed_at(d.pop("closed_at", UNSET))

        def _parse_documents_purged_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                documents_purged_at_type_0 = datetime.datetime.fromisoformat(data)

                return documents_purged_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        documents_purged_at = _parse_documents_purged_at(d.pop("documents_purged_at", UNSET))

        holder_verification = cls(
            id=id,
            domain_id=domain_id,
            fqdn=fqdn,
            holder_kind=holder_kind,
            status=status,
            issued_at=issued_at,
            deadline_at=deadline_at,
            days_left=days_left,
            required_documents=required_documents,
            missing_documents=missing_documents,
            customer_message=customer_message,
            documents=documents,
            submitted_at=submitted_at,
            registrar_submitted_at=registrar_submitted_at,
            closed_at=closed_at,
            documents_purged_at=documents_purged_at,
        )

        holder_verification.additional_properties = d
        return holder_verification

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
