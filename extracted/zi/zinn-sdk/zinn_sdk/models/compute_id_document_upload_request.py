from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.compute_id_document_upload_request_content_type import ComputeIdDocumentUploadRequestContentType

T = TypeVar("T", bound="ComputeIdDocumentUploadRequest")


@_attrs_define
class ComputeIdDocumentUploadRequest:
    """
    Attributes:
        content_type (ComputeIdDocumentUploadRequestContentType):
        size_bytes (int):
    """

    content_type: ComputeIdDocumentUploadRequestContentType
    size_bytes: int

    def to_dict(self) -> dict[str, Any]:
        content_type = self.content_type.value

        size_bytes = self.size_bytes

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "content_type": content_type,
                "size_bytes": size_bytes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        content_type = ComputeIdDocumentUploadRequestContentType(d.pop("content_type"))

        size_bytes = d.pop("size_bytes")

        compute_id_document_upload_request = cls(
            content_type=content_type,
            size_bytes=size_bytes,
        )

        return compute_id_document_upload_request
