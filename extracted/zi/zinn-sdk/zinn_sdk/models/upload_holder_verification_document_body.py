from __future__ import annotations

from collections.abc import Mapping
from io import BytesIO
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .. import types
from ..models.holder_document_kind import HolderDocumentKind
from ..types import File

T = TypeVar("T", bound="UploadHolderVerificationDocumentBody")


@_attrs_define
class UploadHolderVerificationDocumentBody:
    """
    Attributes:
        kind (HolderDocumentKind): `identity` — ID card or passport; `proof_of_address` — a recent utility bill, bank
            statement or registration certificate; `company_register_extract` — an extract from the company register.
        file (File): The document. PDF, JPEG or PNG; 10 MB maximum.
    """

    kind: HolderDocumentKind
    file: File
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        file = self.file.to_tuple()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "file": file,
            }
        )

        return field_dict

    def to_multipart(self) -> types.RequestFiles:
        files: types.RequestFiles = []

        files.append(("kind", (None, str(self.kind.value).encode(), "text/plain")))

        files.append(("file", self.file.to_tuple()))

        for prop_name, prop in self.additional_properties.items():
            files.append((prop_name, (None, str(prop).encode(), "text/plain")))

        return files

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = HolderDocumentKind(d.pop("kind"))

        file = File(payload=BytesIO(d.pop("file")))

        upload_holder_verification_document_body = cls(
            kind=kind,
            file=file,
        )

        upload_holder_verification_document_body.additional_properties = d
        return upload_holder_verification_document_body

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
