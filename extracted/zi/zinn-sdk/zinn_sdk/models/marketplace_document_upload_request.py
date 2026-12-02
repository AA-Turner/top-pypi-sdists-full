from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_document_kind import MarketplaceDocumentKind
from ..models.marketplace_document_upload_request_content_type import MarketplaceDocumentUploadRequestContentType
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceDocumentUploadRequest")


@_attrs_define
class MarketplaceDocumentUploadRequest:
    """
    Attributes:
        kind (MarketplaceDocumentKind): What a stored object is evidence of. `photo_id` covers passport, national
            identity card, driving licence and residence permit — there is no country list, and a student, workplace or
            library card is not government-issued and is not accepted.
        filename (str):
        content_type (MarketplaceDocumentUploadRequestContentType): JPEG, PNG or PDF. An allow-list, not a deny-list.
        size_bytes (int):
        subject_id (UUID | Unset): Required for `photo_id` and `proof_of_address` — a personal document with no person
            satisfies nobody's requirement while looking uploaded on every screen.
    """

    kind: MarketplaceDocumentKind
    filename: str
    content_type: MarketplaceDocumentUploadRequestContentType
    size_bytes: int
    subject_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        filename = self.filename

        content_type = self.content_type.value

        size_bytes = self.size_bytes

        subject_id: str | Unset = UNSET
        if not isinstance(self.subject_id, Unset):
            subject_id = str(self.subject_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "filename": filename,
                "content_type": content_type,
                "size_bytes": size_bytes,
            }
        )
        if subject_id is not UNSET:
            field_dict["subject_id"] = subject_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = MarketplaceDocumentKind(d.pop("kind"))

        filename = d.pop("filename")

        content_type = MarketplaceDocumentUploadRequestContentType(d.pop("content_type"))

        size_bytes = d.pop("size_bytes")

        _subject_id = d.pop("subject_id", UNSET)
        subject_id: UUID | Unset
        if isinstance(_subject_id, Unset):
            subject_id = UNSET
        else:
            subject_id = UUID(_subject_id)

        marketplace_document_upload_request = cls(
            kind=kind,
            filename=filename,
            content_type=content_type,
            size_bytes=size_bytes,
            subject_id=subject_id,
        )

        marketplace_document_upload_request.additional_properties = d
        return marketplace_document_upload_request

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
