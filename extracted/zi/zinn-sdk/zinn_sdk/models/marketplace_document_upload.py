from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_document_upload_grant import MarketplaceDocumentUploadGrant
    from ..models.marketplace_verification_document import MarketplaceVerificationDocument


T = TypeVar("T", bound="MarketplaceDocumentUpload")


@_attrs_define
class MarketplaceDocumentUpload:
    """
    Attributes:
        document (MarketplaceVerificationDocument): A pointer to one uploaded document. The bytes live in object storage
            and are reached only through a short-lived signed URL; the object key is never published.
        upload (MarketplaceDocumentUploadGrant): A presigned upload. The `headers` are part of the grant, not decoration
            — a signature computed over `content-type` fails with a 403 if the uploader omits it.
    """

    document: MarketplaceVerificationDocument
    upload: MarketplaceDocumentUploadGrant
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        document = self.document.to_dict()

        upload = self.upload.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "document": document,
                "upload": upload,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_document_upload_grant import MarketplaceDocumentUploadGrant  # noqa: PLC0415
        from ..models.marketplace_verification_document import MarketplaceVerificationDocument  # noqa: PLC0415

        d = dict(src_dict)
        document = MarketplaceVerificationDocument.from_dict(d.pop("document"))

        upload = MarketplaceDocumentUploadGrant.from_dict(d.pop("upload"))

        marketplace_document_upload = cls(
            document=document,
            upload=upload,
        )

        marketplace_document_upload.additional_properties = d
        return marketplace_document_upload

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
