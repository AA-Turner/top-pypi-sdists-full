from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_document_expiry_basis import MarketplaceDocumentExpiryBasis
from ..models.marketplace_document_kind import MarketplaceDocumentKind
from ..models.marketplace_document_state import MarketplaceDocumentState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminVerificationDocument")


@_attrs_define
class AdminVerificationDocument:
    """
    Attributes:
        id (UUID):
        kind (MarketplaceDocumentKind): What a stored object is evidence of. `photo_id` covers passport, national
            identity card, driving licence and residence permit — there is no country list, and a student, workplace or
            library card is not government-issued and is not accepted.
        state (MarketplaceDocumentState):
        filename (str):
        content_type (str):
        size_bytes (int):
        uploaded_at (datetime.datetime):
        subject_id (None | Unset | UUID):
        rejection_reason (str | Unset):
        expiry_basis (MarketplaceDocumentExpiryBasis | Unset): Why a document stops being valid — docs/82 §7a's two
            deliberately different rules. `document_date` is a photo ID expiring on its own printed date, read off it by a
            reviewer. `fixed_window` is a proof of address refreshed 12 months from acceptance regardless of what the
            document says, because it is evidence of *current* residence and its age is the only thing that matters. Both
            write one `valid_until`, so the payout gate compares one date.
        valid_until (datetime.date | None | Unset): The one date the payout gate and the warning job compare against.
            Null until the document is accepted, and for documents that do not expire.
        uploaded_by (str | Unset):
        reviewed_at (datetime.datetime | None | Unset):
        reviewed_by (str | Unset):
    """

    id: UUID
    kind: MarketplaceDocumentKind
    state: MarketplaceDocumentState
    filename: str
    content_type: str
    size_bytes: int
    uploaded_at: datetime.datetime
    subject_id: None | Unset | UUID = UNSET
    rejection_reason: str | Unset = UNSET
    expiry_basis: MarketplaceDocumentExpiryBasis | Unset = UNSET
    valid_until: datetime.date | None | Unset = UNSET
    uploaded_by: str | Unset = UNSET
    reviewed_at: datetime.datetime | None | Unset = UNSET
    reviewed_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        state = self.state.value

        filename = self.filename

        content_type = self.content_type

        size_bytes = self.size_bytes

        uploaded_at = self.uploaded_at.isoformat()

        subject_id: None | str | Unset
        if isinstance(self.subject_id, Unset):
            subject_id = UNSET
        elif isinstance(self.subject_id, UUID):
            subject_id = str(self.subject_id)
        else:
            subject_id = self.subject_id

        rejection_reason = self.rejection_reason

        expiry_basis: str | Unset = UNSET
        if not isinstance(self.expiry_basis, Unset):
            expiry_basis = self.expiry_basis.value

        valid_until: None | str | Unset
        if isinstance(self.valid_until, Unset):
            valid_until = UNSET
        elif isinstance(self.valid_until, datetime.date):
            valid_until = self.valid_until.isoformat()
        else:
            valid_until = self.valid_until

        uploaded_by = self.uploaded_by

        reviewed_at: None | str | Unset
        if isinstance(self.reviewed_at, Unset):
            reviewed_at = UNSET
        elif isinstance(self.reviewed_at, datetime.datetime):
            reviewed_at = self.reviewed_at.isoformat()
        else:
            reviewed_at = self.reviewed_at

        reviewed_by = self.reviewed_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "state": state,
                "filename": filename,
                "content_type": content_type,
                "size_bytes": size_bytes,
                "uploaded_at": uploaded_at,
            }
        )
        if subject_id is not UNSET:
            field_dict["subject_id"] = subject_id
        if rejection_reason is not UNSET:
            field_dict["rejection_reason"] = rejection_reason
        if expiry_basis is not UNSET:
            field_dict["expiry_basis"] = expiry_basis
        if valid_until is not UNSET:
            field_dict["valid_until"] = valid_until
        if uploaded_by is not UNSET:
            field_dict["uploaded_by"] = uploaded_by
        if reviewed_at is not UNSET:
            field_dict["reviewed_at"] = reviewed_at
        if reviewed_by is not UNSET:
            field_dict["reviewed_by"] = reviewed_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = MarketplaceDocumentKind(d.pop("kind"))

        state = MarketplaceDocumentState(d.pop("state"))

        filename = d.pop("filename")

        content_type = d.pop("content_type")

        size_bytes = d.pop("size_bytes")

        uploaded_at = datetime.datetime.fromisoformat(d.pop("uploaded_at"))

        def _parse_subject_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                subject_id_type_0 = UUID(data)

                return subject_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        subject_id = _parse_subject_id(d.pop("subject_id", UNSET))

        rejection_reason = d.pop("rejection_reason", UNSET)

        _expiry_basis = d.pop("expiry_basis", UNSET)
        expiry_basis: MarketplaceDocumentExpiryBasis | Unset
        if isinstance(_expiry_basis, Unset):
            expiry_basis = UNSET
        else:
            expiry_basis = MarketplaceDocumentExpiryBasis(_expiry_basis)

        def _parse_valid_until(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                valid_until_type_0 = datetime.date.fromisoformat(data)

                return valid_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        valid_until = _parse_valid_until(d.pop("valid_until", UNSET))

        uploaded_by = d.pop("uploaded_by", UNSET)

        def _parse_reviewed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reviewed_at_type_0 = datetime.datetime.fromisoformat(data)

                return reviewed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        reviewed_at = _parse_reviewed_at(d.pop("reviewed_at", UNSET))

        reviewed_by = d.pop("reviewed_by", UNSET)

        admin_verification_document = cls(
            id=id,
            kind=kind,
            state=state,
            filename=filename,
            content_type=content_type,
            size_bytes=size_bytes,
            uploaded_at=uploaded_at,
            subject_id=subject_id,
            rejection_reason=rejection_reason,
            expiry_basis=expiry_basis,
            valid_until=valid_until,
            uploaded_by=uploaded_by,
            reviewed_at=reviewed_at,
            reviewed_by=reviewed_by,
        )

        admin_verification_document.additional_properties = d
        return admin_verification_document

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
