from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_id_document_upload_upload_headers import ComputeIdDocumentUploadUploadHeaders


T = TypeVar("T", bound="ComputeIdDocumentUploadUpload")


@_attrs_define
class ComputeIdDocumentUploadUpload:
    """
    Attributes:
        url (str): A credential until `expires_at`. Never log it.
        method (str):
        headers (ComputeIdDocumentUploadUploadHeaders): Headers the upload must send for the signature to verify.
        expires_at (datetime.datetime):
    """

    url: str
    method: str
    headers: ComputeIdDocumentUploadUploadHeaders
    expires_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        method = self.method

        headers = self.headers.to_dict()

        expires_at = self.expires_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "url": url,
                "method": method,
                "headers": headers,
                "expires_at": expires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_id_document_upload_upload_headers import ComputeIdDocumentUploadUploadHeaders  # noqa: PLC0415

        d = dict(src_dict)
        url = d.pop("url")

        method = d.pop("method")

        headers = ComputeIdDocumentUploadUploadHeaders.from_dict(d.pop("headers"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        compute_id_document_upload_upload = cls(
            url=url,
            method=method,
            headers=headers,
            expires_at=expires_at,
        )

        return compute_id_document_upload_upload
