from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_document_upload_grant_headers import MarketplaceDocumentUploadGrantHeaders


T = TypeVar("T", bound="MarketplaceDocumentUploadGrant")


@_attrs_define
class MarketplaceDocumentUploadGrant:
    """A presigned upload. The `headers` are part of the grant, not decoration — a signature computed over `content-type`
    fails with a 403 if the uploader omits it.

        Attributes:
            url (str):
            method (str):  Example: PUT.
            headers (MarketplaceDocumentUploadGrantHeaders):
            expires_at (datetime.datetime):
    """

    url: str
    method: str
    headers: MarketplaceDocumentUploadGrantHeaders
    expires_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        method = self.method

        headers = self.headers.to_dict()

        expires_at = self.expires_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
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
        from ..models.marketplace_document_upload_grant_headers import MarketplaceDocumentUploadGrantHeaders  # noqa: PLC0415

        d = dict(src_dict)
        url = d.pop("url")

        method = d.pop("method")

        headers = MarketplaceDocumentUploadGrantHeaders.from_dict(d.pop("headers"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        marketplace_document_upload_grant = cls(
            url=url,
            method=method,
            headers=headers,
            expires_at=expires_at,
        )

        marketplace_document_upload_grant.additional_properties = d
        return marketplace_document_upload_grant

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
