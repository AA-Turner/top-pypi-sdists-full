from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="BackupDownloadGrant")


@_attrs_define
class BackupDownloadGrant:
    """A short-lived, presigned grant for one backup archive. ⛔ `url` **is a credential** for the site's entire database
    and files until it expires: never log it, never persist it, never put it in a URL bar you keep. The engine
    deliberately keeps it out of the audit trail for the same reason.

        Attributes:
            url (str): The presigned object-storage URL to fetch the archive from. Hand it straight to the customer's
                browser and let it expire; take a fresh grant rather than caching this one.
            expires_at (datetime.datetime): When the signature stops working. A download that has already started is
                unaffected; a new one after this moment is refused by storage.
            size_bytes (int): The archive's size, as object storage reported it when the backup was stored — so a client can
                warn before a multi-gigabyte download.
            etag (str): The stored object's entity tag, for a client that wants to verify the bytes it received are the
                bytes we hold. Empty when the backend did not report one.
    """

    url: str
    expires_at: datetime.datetime
    size_bytes: int
    etag: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        expires_at = self.expires_at.isoformat()

        size_bytes = self.size_bytes

        etag = self.etag

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "expires_at": expires_at,
                "size_bytes": size_bytes,
                "etag": etag,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        size_bytes = d.pop("size_bytes")

        etag = d.pop("etag")

        backup_download_grant = cls(
            url=url,
            expires_at=expires_at,
            size_bytes=size_bytes,
            etag=etag,
        )

        backup_download_grant.additional_properties = d
        return backup_download_grant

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
