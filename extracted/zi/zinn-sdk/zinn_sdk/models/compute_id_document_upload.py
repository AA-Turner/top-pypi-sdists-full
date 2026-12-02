from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_id_document_upload_upload import ComputeIdDocumentUploadUpload


T = TypeVar("T", bound="ComputeIdDocumentUpload")


@_attrs_define
class ComputeIdDocumentUpload:
    """
    Attributes:
        upload (ComputeIdDocumentUploadUpload):
    """

    upload: ComputeIdDocumentUploadUpload

    def to_dict(self) -> dict[str, Any]:
        upload = self.upload.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "upload": upload,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_id_document_upload_upload import ComputeIdDocumentUploadUpload  # noqa: PLC0415

        d = dict(src_dict)
        upload = ComputeIdDocumentUploadUpload.from_dict(d.pop("upload"))

        compute_id_document_upload = cls(
            upload=upload,
        )

        return compute_id_document_upload
