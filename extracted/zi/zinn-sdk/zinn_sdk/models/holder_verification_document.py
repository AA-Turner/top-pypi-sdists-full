from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.holder_document_kind import HolderDocumentKind
from ..models.holder_verification_document_content_type import HolderVerificationDocumentContentType

T = TypeVar("T", bound="HolderVerificationDocument")


@_attrs_define
class HolderVerificationDocument:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (HolderDocumentKind): `identity` — ID card or passport; `proof_of_address` — a recent utility bill, bank
            statement or registration certificate; `company_register_extract` — an extract from the company register.
        filename (str):
        content_type (HolderVerificationDocumentContentType):
        size_bytes (int):
        uploaded_at (datetime.datetime | None):
        accepted (bool): Staff accepted it and it went to the registry.
        purged (bool): The encrypted copy has been destroyed.
    """

    id: UUID
    kind: HolderDocumentKind
    filename: str
    content_type: HolderVerificationDocumentContentType
    size_bytes: int
    uploaded_at: datetime.datetime | None
    accepted: bool
    purged: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        filename = self.filename

        content_type = self.content_type.value

        size_bytes = self.size_bytes

        uploaded_at: None | str
        if isinstance(self.uploaded_at, datetime.datetime):
            uploaded_at = self.uploaded_at.isoformat()
        else:
            uploaded_at = self.uploaded_at

        accepted = self.accepted

        purged = self.purged

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "filename": filename,
                "content_type": content_type,
                "size_bytes": size_bytes,
                "uploaded_at": uploaded_at,
                "accepted": accepted,
                "purged": purged,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = HolderDocumentKind(d.pop("kind"))

        filename = d.pop("filename")

        content_type = HolderVerificationDocumentContentType(d.pop("content_type"))

        size_bytes = d.pop("size_bytes")

        def _parse_uploaded_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                uploaded_at_type_0 = datetime.datetime.fromisoformat(data)

                return uploaded_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        uploaded_at = _parse_uploaded_at(d.pop("uploaded_at"))

        accepted = d.pop("accepted")

        purged = d.pop("purged")

        holder_verification_document = cls(
            id=id,
            kind=kind,
            filename=filename,
            content_type=content_type,
            size_bytes=size_bytes,
            uploaded_at=uploaded_at,
            accepted=accepted,
            purged=purged,
        )

        holder_verification_document.additional_properties = d
        return holder_verification_document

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
