from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminComputeIdDocumentLinkData")


@_attrs_define
class AdminComputeIdDocumentLinkData:
    """
    Attributes:
        url (str): A credential until `expires_at`. Never log it.
        content_type (str):
        expires_at (datetime.datetime):
    """

    url: str
    content_type: str
    expires_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        content_type = self.content_type

        expires_at = self.expires_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "url": url,
                "content_type": content_type,
                "expires_at": expires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        content_type = d.pop("content_type")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        admin_compute_id_document_link_data = cls(
            url=url,
            content_type=content_type,
            expires_at=expires_at,
        )

        return admin_compute_id_document_link_data
